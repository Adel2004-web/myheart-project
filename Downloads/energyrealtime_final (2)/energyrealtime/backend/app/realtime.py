"""
PB-11 — Moteur temps réel : génère un nouveau point (PB-12), calcule ses features,
le score (modèle + règles, PB-07/08), le persiste, et le diffuse aux clients WebSocket.

Approche : un tampon glissant (les ~8 derniers jours) est recalculé à chaque tick
avec les MÊMES fonctions que le pipeline batch (app/features.py, app/rules.py,
app/scoring.py) — pas de logique de scoring dupliquée. Le tampon reste petit
(~1150 lignes), donc le recalcul complet à chaque tick coûte quelques millisecondes.
"""
from __future__ import annotations

import asyncio
import json
import random
from dataclasses import dataclass, field
from datetime import datetime, timezone

import pandas as pd
from fastapi import WebSocket
from sqlalchemy import text

from app.db import get_session
from app.features import add_lag_features, add_rolling_features, add_time_flags
from app.model import TrainedModel
from app.notifications import AlertDeduplicator, notify_critical_alert
from app.rules import RuleThresholds
from app.scoring import combine_score_and_rules
from app.simulator import SimulationProfile, generate_next_value

BUFFER_MAX_ROWS = 1200  # ~8,3 jours à 10 min/point (couvre le lag 7j = 1008 points)
SEED_HISTORY_DAYS = 9


def add_delta_from_profile(df: pd.DataFrame, profile: SimulationProfile) -> pd.DataFrame:
    """
    Variante temps réel de add_delta_vs_creneau_historique (PB-05) : utilise le
    profil statistique appris sur l'historique complet (PB-12) plutôt que de
    recalculer une moyenne sur le seul tampon glissant, trop petit pour être fiable.
    """
    df = df.copy()
    moyennes = [profile.stats_for(ts)[0] for ts in df["horodatage"]]
    df["moyenne_historique_creneau"] = moyennes
    df["delta_vs_moyenne_creneau"] = df["valeur_kw"] - df["moyenne_historique_creneau"]
    return df


def compute_features_for_buffer(buffer_raw: pd.DataFrame, profile: SimulationProfile) -> pd.DataFrame:
    df = add_time_flags(buffer_raw)
    df = add_rolling_features(df)
    df = add_lag_features(df)
    df = add_delta_from_profile(df, profile)
    # Le tampon temps réel est toujours complet (le simulateur produit un point à
    # chaque tick) : pas de trou de données au sens PB-05. Un point à 0 kW généré
    # par le simulateur (anomalie 'coupure' injectée) est en revanche un vrai
    # candidat 'a_verifier', comme en batch.
    df["flag_donnee_absente"] = False
    df["type_zero"] = None
    df.loc[df["valeur_kw"] == 0, "type_zero"] = "a_verifier"
    return df


class ConnectionManager:
    """Registre des clients WebSocket connectés et diffusion des messages."""

    def __init__(self):
        self._connections: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self._connections.add(websocket)

    def disconnect(self, websocket: WebSocket):
        self._connections.discard(websocket)

    async def broadcast(self, message: dict):
        payload = json.dumps(message, default=str)
        dead = []
        for ws in self._connections:
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._connections.discard(ws)

    @property
    def n_clients(self) -> int:
        return len(self._connections)


@dataclass
class RealtimeEngine:
    capteur_id: int
    profile: SimulationProfile
    buffer_raw: pd.DataFrame  # colonnes: horodatage, valeur_kw
    trained_model: TrainedModel | None = None
    thresholds: RuleThresholds | None = None
    model_id: int | None = None
    anomaly_injection_proba: float = 0.01
    rng: random.Random = field(default_factory=random.Random)
    deduplicator: AlertDeduplicator = field(default_factory=AlertDeduplicator)
    capteur_nom: str = "Canal 1"
    tick_count: int = 0
    last_tick_at: datetime | None = None

    def compute_next_point(self) -> dict:
        """
        Calcul pur (aucun accès DB/réseau) : génère le prochain point, met à jour
        le tampon, calcule ses features et son score. Retourne le résultat pour ce
        nouveau point sous forme de dict prêt à persister/diffuser.
        """
        last_ts = self.buffer_raw["horodatage"].iloc[-1]
        last_val = self.buffer_raw["valeur_kw"].iloc[-1]
        new_ts = last_ts + pd.Timedelta(minutes=10)

        new_val, anomaly_injected = generate_next_value(
            last_val, new_ts, self.profile, self.rng, self.anomaly_injection_proba
        )

        new_row = pd.DataFrame({"horodatage": [new_ts], "valeur_kw": [new_val]})
        self.buffer_raw = pd.concat([self.buffer_raw, new_row], ignore_index=True)
        if len(self.buffer_raw) > BUFFER_MAX_ROWS:
            self.buffer_raw = self.buffer_raw.iloc[-BUFFER_MAX_ROWS:].reset_index(drop=True)

        buffer_feat = compute_features_for_buffer(self.buffer_raw, self.profile)

        score_anomalie = None
        niveau_alerte = None
        regle_declenchee = None
        if self.trained_model is not None and self.thresholds is not None:
            scored = combine_score_and_rules(buffer_feat, self.trained_model, self.thresholds)
            last = scored.iloc[-1]
            score_anomalie = None if pd.isna(last["score_anomalie"]) else float(last["score_anomalie"])
            niveau_alerte = last["niveau_alerte"]
            regle_declenchee = last["regle_declenchee"]

        return {
            "horodatage": new_ts,
            "valeur_kw": new_val,
            "score_anomalie": score_anomalie,
            "niveau_alerte": niveau_alerte,
            "regle_declenchee": regle_declenchee,
            "anomaly_injected": anomaly_injected,  # vérité de simulation, absente en prod réelle
        }

    def persist(self, point: dict) -> int:
        """Insère la mesure simulée + son résultat de scoring en base. Retourne mesure_id."""
        with get_session() as session:
            result = session.execute(
                text("""
                    INSERT INTO fact_mesures (capteur_id, horodatage, valeur, source)
                    VALUES (:capteur_id, :horodatage, :valeur, 'simulateur')
                    ON CONFLICT (capteur_id, horodatage) DO UPDATE SET valeur = EXCLUDED.valeur
                    RETURNING mesure_id
                """),
                {"capteur_id": self.capteur_id, "horodatage": point["horodatage"].to_pydatetime(),
                 "valeur": point["valeur_kw"]},
            )
            mesure_id = result.fetchone()[0]

            if point["niveau_alerte"] is not None:
                session.execute(
                    text("""
                        INSERT INTO fact_resultats (mesure_id, model_id, score_anomalie, niveau_alerte, regle_declenchee)
                        VALUES (:mesure_id, :model_id, :score_anomalie, :niveau_alerte, :regle_declenchee)
                        ON CONFLICT (mesure_id) DO UPDATE SET
                            model_id = EXCLUDED.model_id,
                            score_anomalie = EXCLUDED.score_anomalie,
                            niveau_alerte = EXCLUDED.niveau_alerte,
                            regle_declenchee = EXCLUDED.regle_declenchee
                    """),
                    {"mesure_id": mesure_id, "model_id": self.model_id,
                     "score_anomalie": point["score_anomalie"], "niveau_alerte": point["niveau_alerte"],
                     "regle_declenchee": point["regle_declenchee"]},
                )
        return mesure_id


def seed_buffer_from_db(capteur_id: int) -> pd.DataFrame:
    """Charge les derniers jours de mesures réelles pour amorcer le tampon (lags PB-05)."""
    with get_session() as session:
        rows = session.execute(text("""
            SELECT horodatage, valeur FROM fact_mesures
            WHERE capteur_id = :capteur_id
            ORDER BY horodatage DESC
            LIMIT :limit
        """), {"capteur_id": capteur_id, "limit": BUFFER_MAX_ROWS}).fetchall()

    if not rows:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        return pd.DataFrame({"horodatage": [now], "valeur_kw": [400.0]})

    df = pd.DataFrame([(r.horodatage, float(r.valeur)) for r in rows], columns=["horodatage", "valeur_kw"])
    return df.sort_values("horodatage").reset_index(drop=True)


async def run_realtime_loop(engine: RealtimeEngine, manager: ConnectionManager, interval_seconds: float):
    """
    Boucle infinie : tick -> persist -> notifier si besoin -> broadcast -> pause.
    Robustesse : AUCUNE exception ne doit pouvoir arrêter cette tâche de fond
    silencieusement (une tâche asyncio dont l'exception n'est jamais lue meurt
    sans rien signaler ailleurs dans l'application) — tout est donc capturé et
    journalisé ici, y compris compute_next_point() lui-même.
    """
    from app.logging_config import get_logger
    from app.metrics import alerts_total, realtime_tick_errors_total, realtime_ticks_total

    logger = get_logger("energyrealtime.realtime")

    tick_count = 0
    while True:
        try:
            point = engine.compute_next_point()
            tick_count += 1
            engine.tick_count = tick_count
            engine.last_tick_at = datetime.now(timezone.utc)
            realtime_ticks_total.inc()
            if point["niveau_alerte"] in ("warning", "critical"):
                alerts_total.labels(niveau=point["niveau_alerte"]).inc()

            logger.info(
                "tick",
                extra={
                    "ctx_tick": tick_count,
                    "ctx_horodatage": str(point["horodatage"]),
                    "ctx_valeur_kw": point["valeur_kw"],
                    "ctx_niveau_alerte": point["niveau_alerte"],
                },
            )

            try:
                engine.persist(point)
            except Exception as exc:  # ne bloque jamais la diffusion pour un souci DB ponctuel
                logger.warning("erreur de persistance ignorée", extra={"ctx_erreur": str(exc)})

            if engine.deduplicator.should_notify(point["niveau_alerte"], point["horodatage"]):
                try:
                    await notify_critical_alert(point, engine.capteur_nom)
                except Exception as exc:  # une notification en échec ne doit jamais casser la boucle
                    logger.warning("erreur de notification ignorée", extra={"ctx_erreur": str(exc)})

            await manager.broadcast(point)
        except Exception:
            realtime_tick_errors_total.inc()
            logger.exception("erreur dans la boucle temps réel (tick ignoré, la boucle continue)")

        await asyncio.sleep(interval_seconds)
