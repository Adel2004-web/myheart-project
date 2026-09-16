"""
Service "Données" (/api/data) — accès aux mesures brutes et déclenchement
du pipeline d'ingestion (PB-05). Responsabilité : tout ce qui touche à la
donnée telle que mesurée, sans interprétation (pas de score, pas d'alerte).
"""
from __future__ import annotations

import shutil
import tempfile

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy import text

from app.db import get_session
from app.scoring import get_capteur_id
from app.security import get_current_user
from app.serializers import row_to_point

router = APIRouter(prefix="/api/data", tags=["data"])


@router.get("/mesures/recent")
def get_mesures_recentes(limit: int = 300, _user: str = Depends(get_current_user)):
    """Historique récent (mesure + score + alerte) pour le graphique de tendance."""
    limit = max(1, min(limit, 2000))
    try:
        with get_session() as session:
            capteur_id = get_capteur_id(session)
            rows = session.execute(text("""
                SELECT m.horodatage, m.valeur, r.score_anomalie, r.niveau_alerte, r.regle_declenchee
                FROM fact_mesures m
                LEFT JOIN fact_resultats r ON r.mesure_id = m.mesure_id
                WHERE m.capteur_id = :capteur_id
                ORDER BY m.horodatage DESC
                LIMIT :limit
            """), {"capteur_id": capteur_id, "limit": limit}).fetchall()
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Base de données indisponible : {exc}") from exc

    points = [row_to_point(r) for r in rows]
    points.reverse()  # ordre chronologique pour le graphique
    return {"capteur_id": capteur_id, "points": points}


@router.post("/pipeline/run")
async def run_pipeline_endpoint(file: UploadFile, _user: str = Depends(get_current_user)):
    """PB-05 — Nettoyage + feature engineering + insertion des mesures réelles."""
    from app.pipeline import run_pipeline  # import différé : évite un cycle au chargement du module

    if not file.filename.endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Le fichier doit être un .xlsx (export courbe de charge).")

    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name

    try:
        summary = run_pipeline(tmp_path)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Échec du pipeline : {exc}") from exc

    return {"status": "ok", "resume": summary}
