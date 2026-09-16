"""
PB-14 — Alerting externe (Slack et/ou Discord) sur les alertes 'critical'.

Design :
  - build_alert_message() : construction du texte, pure et testable sans réseau.
  - send_slack_notification() / send_discord_notification() : appels HTTP async
    vers les webhooks configurés (échec silencieux et journalisé, ne doit jamais
    interrompre la boucle temps réel — cf. PB-01, KPI "notification < 5 min").
  - AlertDeduplicator : évite les doublons — ne notifie qu'au passage à 'critical'
    (front montant), avec un délai de garde pour absorber le bruit ponctuel.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass

import httpx
import pandas as pd

from app.config import settings
from app.logging_config import get_logger

logger = get_logger("energyrealtime.notifications")

NOTIFICATION_COOLDOWN = pd.Timedelta(minutes=30)  # anti-doublon en temps "métier" simulé
HTTP_TIMEOUT_SECONDS = 5.0


def build_alert_message(point: dict, capteur_nom: str = "Canal 1") -> str:
    regle = point.get("regle_declenchee") or "score du modèle"
    score = point.get("score_anomalie")
    score_txt = f"{score:.2f}" if score is not None else "n/a"
    demo_tag = f" [démo: {point['anomaly_injected']}]" if point.get("anomaly_injected") else ""
    return (
        f"🚨 Anomalie critique détectée — {capteur_nom}{demo_tag}\n"
        f"Horodatage : {point['horodatage']}\n"
        f"Valeur : {point['valeur_kw']:.1f} kW\n"
        f"Règle déclenchée : {regle}\n"
        f"Score du modèle : {score_txt}"
    )


async def send_slack_notification(message: str) -> bool:
    if not settings.slack_webhook_url:
        return False
    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS) as client:
            resp = await client.post(settings.slack_webhook_url, json={"text": message})
            return resp.status_code < 300
    except Exception as exc:
        logger.warning("échec envoi Slack", extra={"ctx_erreur": str(exc)})
        return False


async def send_discord_notification(message: str) -> bool:
    if not settings.discord_webhook_url:
        return False
    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS) as client:
            resp = await client.post(settings.discord_webhook_url, json={"content": message})
            return resp.status_code < 300
    except Exception as exc:
        logger.warning("échec envoi Discord", extra={"ctx_erreur": str(exc)})
        return False


async def notify_critical_alert(point: dict, capteur_nom: str = "Canal 1") -> None:
    channel = settings.notification_channel
    if channel == "none":
        return

    message = build_alert_message(point, capteur_nom)
    tasks = []
    if channel in ("slack", "both"):
        tasks.append(send_slack_notification(message))
    if channel in ("discord", "both"):
        tasks.append(send_discord_notification(message))
    if not tasks:
        return
    # gather avec return_exceptions=True : un webhook en échec ne doit jamais
    # remonter d'exception dans la boucle temps réel appelante.
    await asyncio.gather(*tasks, return_exceptions=True)


@dataclass
class AlertDeduplicator:
    """
    Ne laisse passer une notification qu'au passage 'non-critical -> critical'
    (front montant), avec un délai de garde minimum entre deux notifications
    pour absorber le flapping (une alerte qui oscille critical/normal en boucle).
    """
    dernier_niveau: str = "normal"
    derniere_notification_ts: pd.Timestamp | None = None

    def should_notify(self, niveau_alerte: str | None, horodatage: pd.Timestamp) -> bool:
        est_transition_montante = niveau_alerte == "critical" and self.dernier_niveau != "critical"
        delai_ok = (
            self.derniere_notification_ts is None
            or (horodatage - self.derniere_notification_ts) >= NOTIFICATION_COOLDOWN
        )
        notifier = est_transition_montante and delai_ok

        self.dernier_niveau = niveau_alerte or "normal"
        if notifier:
            self.derniere_notification_ts = horodatage
        return notifier
