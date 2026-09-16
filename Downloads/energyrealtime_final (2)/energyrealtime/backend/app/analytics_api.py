"""
Service "Analyse" (/api/analytics) — interprétation des données : score du
modèle ML, indicateurs de synthèse, versions de modèles. Responsabilité :
tout ce qui relève du Machine Learning et de l'agrégation, jamais l'écriture
de mesures brutes.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text

from app.db import get_session
from app.registry import get_active_model, list_models
from app.scoring import get_capteur_id
from app.security import get_current_user

router = APIRouter(prefix="/api/analytics", tags=["analytics"])

# "24h" au sens du temps métier simulé (pas = 10 min) : 144 points = 24h.
POINTS_PAR_24H = 144


@router.get("/kpis")
def get_kpis(_user: str = Depends(get_current_user)):
    """Indicateurs de synthèse affichés en tête du dashboard."""
    try:
        with get_session() as session:
            capteur_id = get_capteur_id(session)

            dernier = session.execute(text("""
                SELECT m.horodatage, m.valeur, r.score_anomalie, r.niveau_alerte
                FROM fact_mesures m
                LEFT JOIN fact_resultats r ON r.mesure_id = m.mesure_id
                WHERE m.capteur_id = :capteur_id
                ORDER BY m.horodatage DESC LIMIT 1
            """), {"capteur_id": capteur_id}).fetchone()

            compte_24h = session.execute(text("""
                SELECT r.niveau_alerte, COUNT(*) AS n
                FROM fact_resultats r
                JOIN fact_mesures m ON m.mesure_id = r.mesure_id
                WHERE m.capteur_id = :capteur_id
                AND m.horodatage >= (SELECT MAX(horodatage) FROM fact_mesures WHERE capteur_id = :capteur_id)
                                      - (INTERVAL '10 minutes' * :points)
                GROUP BY r.niveau_alerte
            """), {"capteur_id": capteur_id, "points": POINTS_PAR_24H}).fetchall()
            compte = {row.niveau_alerte: row.n for row in compte_24h}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Base de données indisponible : {exc}") from exc

    modele = get_active_model()
    metriques = modele.metriques if modele else None
    f1_critical = None
    if metriques and isinstance(metriques, dict):
        try:
            f1_critical = metriques["resultats"]["large"]["seuil_critical_uniquement"]["f1"]
        except (KeyError, TypeError):
            f1_critical = None

    return {
        "derniere_valeur_kw": float(dernier.valeur) if dernier else None,
        "dernier_score": float(dernier.score_anomalie) if dernier and dernier.score_anomalie is not None else None,
        "dernier_niveau": dernier.niveau_alerte if dernier else None,
        "derniere_horodatage": dernier.horodatage.isoformat() if dernier else None,
        "alertes_warning_24h": int(compte.get("warning", 0)),
        "alertes_critical_24h": int(compte.get("critical", 0)),
        "modele_version": modele.version if modele else None,
        "modele_f1_critical": f1_critical,
    }


@router.get("/models")
def get_models(_user: str = Depends(get_current_user)):
    """Liste des modèles entraînés (versioning, PB-09)."""
    try:
        models = list_models()
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Base de données indisponible : {exc}") from exc

    return {
        "models": [
            {
                "model_id": m.model_id,
                "version": m.version,
                "statut": m.statut,
                "date_entrainement": m.date_entrainement,
                "metriques": m.metriques,
            }
            for m in models
        ]
    }
