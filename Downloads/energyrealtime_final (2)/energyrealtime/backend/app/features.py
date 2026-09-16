"""
PB-05 — Feature engineering pour la détection d'anomalies.

Construit, à partir de la série nettoyée (voir data_cleaning.py), les variables
utilisées par le modèle Isolation Forest (PB-07) et par les règles métier (PB-06/08) :
  - moyennes / écarts-types glissants (1h, 6h, 24h)
  - valeurs décalées (lags) : t-10min, t-24h, t-7j
  - flags temporels : nuit, week-end
  - écart à la moyenne historique du même créneau horaire (jour ouvré / week-end)
"""
from __future__ import annotations

import pandas as pd

# Bornes horaires "nuit" pour un bâtiment tertiaire (hors présence attendue)
HEURE_DEBUT_NUIT = 20  # 20h
HEURE_FIN_NUIT = 6     # 6h

ROLLING_WINDOWS = {
    "1h": "1h",
    "6h": "6h",
    "24h": "24h",
}

LAGS = {
    "lag_10min": 1,
    "lag_24h": 144,   # 24h / 10min
    "lag_7j": 1008,   # 7 jours / 10min
}


def add_time_flags(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    heure = df["horodatage"].dt.hour
    df["flag_nuit"] = (heure >= HEURE_DEBUT_NUIT) | (heure < HEURE_FIN_NUIT)
    df["flag_weekend"] = df["horodatage"].dt.dayofweek >= 5
    return df


def add_rolling_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    indexed = df.set_index("horodatage")
    for label, window in ROLLING_WINDOWS.items():
        roll = indexed["valeur_kw"].rolling(window, min_periods=1)
        df[f"moyenne_glissante_{label}"] = roll.mean().values
        df[f"ecart_type_glissant_{label}"] = roll.std().values
    return df


def add_lag_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for label, periods in LAGS.items():
        df[label] = df["valeur_kw"].shift(periods)
    return df


def add_delta_vs_creneau_historique(df: pd.DataFrame) -> pd.DataFrame:
    """
    Écart entre la valeur courante et la moyenne historique du même créneau
    (heure:minute x jour ouvré/week-end), calculée sur l'ensemble de l'historique
    disponible. Un fort écart positif ou négatif est un signal utilisé par
    la règle "dérive" / "activité anormale" (PB-06).
    """
    df = df.copy()
    df["creneau"] = df["horodatage"].dt.strftime("%H:%M")
    moyenne_creneau = (
        df.groupby(["creneau", "flag_weekend"])["valeur_kw"]
        .transform("mean")
    )
    df["moyenne_historique_creneau"] = moyenne_creneau
    df["delta_vs_moyenne_creneau"] = df["valeur_kw"] - df["moyenne_historique_creneau"]
    df = df.drop(columns=["creneau"])
    return df


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """Applique l'ensemble du feature engineering PB-05 sur la série nettoyée."""
    df = add_time_flags(df)
    df = add_rolling_features(df)
    df = add_lag_features(df)
    df = add_delta_vs_creneau_historique(df)
    return df


FEATURE_COLUMNS = [
    "horodatage",
    "valeur_kw",
    "flag_donnee_absente",
    "type_zero",
    "flag_nuit",
    "flag_weekend",
    "moyenne_glissante_1h", "ecart_type_glissant_1h",
    "moyenne_glissante_6h", "ecart_type_glissant_6h",
    "moyenne_glissante_24h", "ecart_type_glissant_24h",
    "lag_10min", "lag_24h", "lag_7j",
    "moyenne_historique_creneau", "delta_vs_moyenne_creneau",
]
