"""
PB-12 — Simulateur de flux temps réel.

Génère de nouvelles valeurs plausibles en continu (pas de rejeu de l'historique) :
  - un profil statistique (moyenne/écart-type par créneau horaire x jour ouvré/week-end)
    est appris une fois depuis les mesures réelles en base (fact_mesures) ;
  - chaque nouveau point est généré par un modèle AR(1) simple : il reste proche du
    point précédent (forte autocorrélation observée sur les données réelles, ~0.99)
    tout en étant progressivement ramené vers la moyenne du créneau courant ;
  - une anomalie synthétique peut être injectée occasionnellement (probabilité
    configurable) pour pouvoir démontrer les alertes en conditions réalistes (PB-18).
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import text

from app.db import get_session

SAMPLING_INTERVAL = timedelta(minutes=10)

AR_ALPHA = 0.90       # persistance : poids du point précédent
NOISE_STD_KW = 25.0   # bruit court terme, calibré sur l'écart-type des variations réelles (~33 kW)

ANOMALY_TYPES = ["pic", "coupure"]


@dataclass
class SimulationProfile:
    """Moyenne/écart-type historiques par créneau (heure, minute, week-end)."""
    table: dict  # clé (heure, minute, weekend) -> (mean, std)
    valeur_moyenne_globale: float

    def stats_for(self, ts: datetime) -> tuple[float, float]:
        key = (ts.hour, ts.minute - (ts.minute % 10), ts.weekday() >= 5)
        if key in self.table:
            return self.table[key]
        return self.valeur_moyenne_globale, NOISE_STD_KW


def build_profile_from_db(capteur_id: int) -> SimulationProfile:
    """Construit le profil statistique à partir des mesures réelles en base."""
    with get_session() as session:
        rows = session.execute(text("""
            SELECT EXTRACT(HOUR FROM horodatage)::int AS heure,
                   (EXTRACT(MINUTE FROM horodatage)::int / 10) * 10 AS minute,
                   EXTRACT(DOW FROM horodatage)::int IN (0, 6) AS weekend,
                   AVG(valeur)::float AS moyenne,
                   COALESCE(STDDEV(valeur), 0)::float AS ecart_type
            FROM fact_mesures
            WHERE capteur_id = :capteur_id
            GROUP BY 1, 2, 3
        """), {"capteur_id": capteur_id}).fetchall()

    table = {(r.heure, r.minute, r.weekend): (r.moyenne, r.ecart_type or NOISE_STD_KW) for r in rows}
    moyenne_globale = sum(v[0] for v in table.values()) / len(table) if table else 400.0
    return SimulationProfile(table=table, valeur_moyenne_globale=moyenne_globale)


def generate_next_value(
    previous_value: float,
    timestamp: datetime,
    profile: SimulationProfile,
    rng: random.Random,
    anomaly_injection_proba: float = 0.0,
) -> tuple[float, str | None]:
    """
    Retourne (valeur_generee, type_anomalie_injectee ou None).
    Modèle AR(1) : new = alpha * previous + (1 - alpha) * moyenne_creneau + bruit.
    """
    moyenne_creneau, _ = profile.stats_for(timestamp)
    bruit = rng.gauss(0, NOISE_STD_KW)
    value = AR_ALPHA * previous_value + (1 - AR_ALPHA) * moyenne_creneau + bruit
    value = max(value, 0.0)

    anomaly_type = None
    if anomaly_injection_proba > 0 and rng.random() < anomaly_injection_proba:
        anomaly_type = rng.choice(ANOMALY_TYPES)
        if anomaly_type == "pic":
            value = value + rng.uniform(3, 5) * NOISE_STD_KW * 3  # pic ponctuel très marqué
        elif anomaly_type == "coupure":
            value = 0.0

    return round(value, 2), anomaly_type


def initial_value(profile: SimulationProfile, timestamp: datetime) -> float:
    moyenne, _ = profile.stats_for(timestamp)
    return moyenne
