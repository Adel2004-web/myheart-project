"""
Service "Alertes" (/api/alerts) — journal des anomalies détectées et état
de la configuration de notification externe (PB-14). Responsabilité :
tout ce qui concerne le signalement, jamais le calcul du score lui-même.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text

from app.config import settings
from app.db import get_session
from app.scoring import get_capteur_id
from app.security import get_current_user
from app.serializers import row_to_point

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.get("/log")
def get_journal_alertes(limit: int = 50, _user: str = Depends(get_current_user)):
    """Journal des alertes (warning/critical uniquement), les plus récentes d'abord."""
    limit = max(1, min(limit, 500))
    try:
        with get_session() as session:
            capteur_id = get_capteur_id(session)
            rows = session.execute(text("""
                SELECT m.horodatage, m.valeur, r.score_anomalie, r.niveau_alerte, r.regle_declenchee
                FROM fact_resultats r
                JOIN fact_mesures m ON m.mesure_id = r.mesure_id
                WHERE m.capteur_id = :capteur_id AND r.niveau_alerte IN ('warning', 'critical')
                ORDER BY m.horodatage DESC
                LIMIT :limit
            """), {"capteur_id": capteur_id, "limit": limit}).fetchall()
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Base de données indisponible : {exc}") from exc

    return {"capteur_id": capteur_id, "alertes": [row_to_point(r) for r in rows]}


@router.get("/config")
def get_notification_config(_user: str = Depends(get_current_user)):
    """État de la configuration d'alerting externe (PB-14), sans exposer les webhooks."""
    return {
        "canal": settings.notification_channel,
        "slack_configure": bool(settings.slack_webhook_url),
        "discord_configure": bool(settings.discord_webhook_url),
    }
