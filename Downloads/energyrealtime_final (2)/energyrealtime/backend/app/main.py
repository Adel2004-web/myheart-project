import asyncio
import os
import random
import sys
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app.alerts_api import router as alerts_router
from app.analytics_api import router as analytics_router
from app.auth_api import router as auth_router
from app.config import settings
from app.data_api import router as data_router
from app.db import check_db_connection, get_session
from app.logging_config import configure_logging, get_logger
from app.metrics import database_up, http_request_duration_seconds, http_requests_total, model_f1_critical
from app.registry import get_active_model
from app.realtime import ConnectionManager, RealtimeEngine, run_realtime_loop, seed_buffer_from_db
from app.rules import RuleThresholds
from app.scoring import get_capteur_id
from app.security import verify_token_string
from app.simulator import build_profile_from_db

configure_logging(settings.log_level)
logger = get_logger("energyrealtime.main")

# /app (racine du backend, contient train.py) — ajouté explicitement au sys.path
# pour pouvoir réutiliser train.split_train_test() sans dupliquer cette logique.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

connection_manager = ConnectionManager()


def _extract_f1_critical(metriques: dict | None) -> float | None:
    if not metriques or not isinstance(metriques, dict):
        return None
    try:
        return metriques["resultats"]["large"]["seuil_critical_uniquement"]["f1"]
    except (KeyError, TypeError):
        return None


async def start_realtime_engine(app: FastAPI):
    """
    PB-11/PB-12 — Démarre la simulation temps réel en tâche de fond au lancement
    de l'API. Se dégrade proprement si la base est vide (pas de mesures / modèle
    entraîné) : le simulateur démarre quand même, sans score tant qu'aucun
    modèle n'est disponible (relancer le pipeline + train.py l'active).
    """
    if not settings.realtime_enabled:
        logger.info("realtime désactivé (REALTIME_ENABLED=false)")
        return

    try:
        with get_session() as session:
            capteur_id = get_capteur_id(session)
        profile = build_profile_from_db(capteur_id)
        buffer_raw = seed_buffer_from_db(capteur_id)

        trained_model, thresholds, model_id = None, None, None
        active = get_active_model()
        if active is not None:
            try:
                from app.model import load_model
                from train import DEFAULT_DATASET, split_train_test
                import pandas as pd

                trained_model = load_model(active.chemin_fichier)
                model_id = active.model_id
                if os.path.exists(DEFAULT_DATASET):
                    dataset = pd.read_parquet(DEFAULT_DATASET)
                    train_split, _ = split_train_test(dataset, test_months=2)
                    thresholds = RuleThresholds.from_train_set(train_split)
                f1 = _extract_f1_critical(active.metriques)
                if f1 is not None:
                    model_f1_critical.set(f1)
            except Exception as exc:
                logger.warning("modèle actif non chargeable, scoring désactivé", extra={"ctx_erreur": str(exc)})

        engine = RealtimeEngine(
            capteur_id=capteur_id,
            profile=profile,
            buffer_raw=buffer_raw,
            trained_model=trained_model,
            thresholds=thresholds,
            model_id=model_id,
            anomaly_injection_proba=settings.realtime_anomaly_proba,
            rng=random.Random(),
        )
        app.state.realtime_engine = engine
        app.state.realtime_task = asyncio.create_task(
            run_realtime_loop(engine, connection_manager, settings.realtime_interval_seconds)
        )
        logger.info(
            "realtime démarré",
            extra={
                "ctx_intervalle_secondes": settings.realtime_interval_seconds,
                "ctx_modele_version": trained_model.version if trained_model else None,
            },
        )
    except Exception as exc:
        logger.error("échec du démarrage realtime, simulateur désactivé pour cette session",
                      extra={"ctx_erreur": str(exc)})


@asynccontextmanager
async def lifespan(app: FastAPI):
    await start_realtime_engine(app)
    yield
    task = getattr(app.state, "realtime_task", None)
    if task is not None:
        task.cancel()


app = FastAPI(
    title="EnergyRealtime API",
    description="Supervision énergétique temps réel — détection d'anomalies & alerting.",
    version="0.1.0",
    lifespan=lifespan,
)

# PB-13 — le dashboard React (frontend/, autre origine/port) doit pouvoir appeler l'API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allow_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(data_router)
app.include_router(analytics_router)
app.include_router(alerts_router)


@app.middleware("http")
async def track_http_metrics(request: Request, call_next):
    """PB-16 — compte et chronomètre chaque requête HTTP pour Prometheus."""
    start = time.perf_counter()
    response = await call_next(request)
    duration = time.perf_counter() - start

    # request.url.path brut (pas de template de route ici) : suffisant pour ce projet
    # (peu de routes, pas de cardinalité explosive comme sur une grosse API publique).
    path = request.url.path
    http_requests_total.labels(method=request.method, path=path, status=response.status_code).inc()
    http_request_duration_seconds.labels(method=request.method, path=path).observe(duration)
    return response


@app.get("/metrics", tags=["monitoring"])
def metrics():
    """PB-16 — métriques au format Prometheus, scrapées par le service `prometheus`."""
    db_ok = check_db_connection()
    database_up.set(1 if db_ok else 0)
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/api/health", tags=["monitoring"])
def health_check():
    """
    Endpoint de santé (PB-16).
    Vérifie que l'API répond ET que la base PostgreSQL est joignable.
    """
    db_ok = check_db_connection()
    database_up.set(1 if db_ok else 0)
    status = "ok" if db_ok else "degraded"
    return {
        "status": status,
        "database": "up" if db_ok else "down",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/", tags=["monitoring"])
def root():
    return {"message": "EnergyRealtime API — voir /docs pour la documentation OpenAPI"}


@app.get("/live", response_class=HTMLResponse, tags=["monitoring"])
def live_page():
    """Page de suivi en direct (vérification visuelle du flux WebSocket PB-11, base de PB-13)."""
    path = os.path.join(os.path.dirname(__file__), "static", "live.html")
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


@app.websocket("/ws/mesures")
async def websocket_mesures(websocket: WebSocket, token: str = Query(default=None)):
    """
    PB-11 — Canal temps réel : diffuse chaque nouvelle mesure simulée (PB-12)
    avec son score d'anomalie et son niveau d'alerte, dès qu'elle est calculée.
    Message JSON : {horodatage, valeur_kw, score_anomalie, niveau_alerte,
                     regle_declenchee, anomaly_injected}

    Authentification : un WebSocket ne peut pas porter de header Authorization
    au moment du handshake — le jeton JWT est donc passé en paramètre de requête
    (?token=...), seule option standard pour ce protocole.
    """
    if not token or verify_token_string(token) is None:
        await websocket.close(code=4401)  # 4401 = zone réservée à l'application ("Unauthorized")
        return

    from app.metrics import websocket_clients

    await connection_manager.connect(websocket)
    websocket_clients.set(connection_manager.n_clients)
    try:
        while True:
            # Le client n'a rien à envoyer ; on attend juste pour détecter la déconnexion.
            await websocket.receive_text()
    except WebSocketDisconnect:
        connection_manager.disconnect(websocket)
        websocket_clients.set(connection_manager.n_clients)


@app.get("/api/realtime/status", tags=["pipeline"])
def realtime_status():
    """Petit endpoint de diagnostic : le simulateur tourne-t-il, avec quel modèle ?"""
    engine = getattr(app.state, "realtime_engine", None)
    if engine is None:
        return {"running": False}
    return {
        "running": True,
        "capteur_id": engine.capteur_id,
        "model_version": engine.trained_model.version if engine.trained_model else None,
        "scoring_enabled": engine.trained_model is not None,
        "n_clients_connectes": connection_manager.n_clients,
        "buffer_size": len(engine.buffer_raw),
        "tick_count": engine.tick_count,
        "last_tick_at": engine.last_tick_at.isoformat() if engine.last_tick_at else None,
    }
