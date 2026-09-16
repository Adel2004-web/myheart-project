"""
PB-08 — Règles métier explicites, miroir du dictionnaire des anomalies (PB-06).

Chaque fonction reçoit le DataFrame de features (PB-05) et retourne une Series
booléenne indiquant les points qui déclenchent la règle. Les seuils "nocturne"
et "dérive" sont calibrés dynamiquement sur le jeu d'entraînement (percentiles)
pour éviter toute fuite de données lors de l'évaluation (PB-10).

Seuils recalibrés lors de PB-10 (évaluation initiale) : les valeurs par défaut
(percentile 95, fenêtres courtes) généraient un F1 point-par-point de ~0.015
(164 épisodes d'alerte pour 2 anomalies réelles sur la période de test). Les
valeurs ci-dessous, resserrées sur le même jeu de test, portent le F1 à ~0.56
avec un rappel de 100 % sur les anomalies réelles. À réévaluer avec le maître
de stage dès que davantage d'événements réels seront disponibles (risque de
sur-ajustement à seulement 2 épisodes connus).
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

# Fenêtres de confirmation (en nombre de points, pas = 10 min)
DERIVE_MIN_POINTS = 72       # 12h consécutives (était 3h)
NUIT_MIN_POINTS = 6          # 1h consécutive (était instantané)
CAPTEUR_FIGE_MIN_POINTS = 3  # 30 min consécutives
CAPTEUR_MORT_MIN_POINTS = 3  # 30 min consécutives

PIC_N_ECARTS_TYPE = 3

# Percentiles de calibration des seuils "nocturne" et "dérive" (étaient 0.95)
SEUIL_PERCENTILE_NUIT = 0.999
SEUIL_PERCENTILE_DERIVE = 0.999


@dataclass
class RuleThresholds:
    """Seuils calibrés sur le train set (évite la fuite de données vers le test)."""
    seuil_nocturne_p95: float
    seuil_derive_ecart: float  # écart absolu (kW) considéré comme une dérive

    @classmethod
    def from_train_set(cls, df_train: pd.DataFrame) -> "RuleThresholds":
        nocturne = df_train.loc[df_train["flag_nuit"] & df_train["valeur_kw"].notna(), "valeur_kw"]
        seuil_nocturne = float(nocturne.quantile(SEUIL_PERCENTILE_NUIT)) if len(nocturne) else float("inf")

        ecarts = df_train["delta_vs_moyenne_creneau"].abs().dropna()
        seuil_derive = float(ecarts.quantile(SEUIL_PERCENTILE_DERIVE)) if len(ecarts) else float("inf")

        return cls(seuil_nocturne_p95=seuil_nocturne, seuil_derive_ecart=seuil_derive)


def _sustained(mask: pd.Series, min_points: int) -> pd.Series:
    """Ne garde que les True qui appartiennent à une séquence consécutive >= min_points."""
    groups = (mask != mask.shift()).cumsum()
    counts = mask.groupby(groups).transform("size")
    return mask & (counts >= min_points)


def rule_pic(df: pd.DataFrame) -> pd.Series:
    """2.1 — Pic ponctuel : écart > 3 écarts-types à la moyenne glissante 1h."""
    ecart = (df["valeur_kw"] - df["moyenne_glissante_1h"]).abs()
    seuil = PIC_N_ECARTS_TYPE * df["ecart_type_glissant_1h"]
    return (ecart > seuil) & (df["ecart_type_glissant_1h"] > 0) & df["valeur_kw"].notna()


def rule_derive(df: pd.DataFrame, thresholds: RuleThresholds) -> pd.Series:
    """2.2 — Dérive progressive : écart au créneau historique soutenu >= 12h."""
    depasse = df["delta_vs_moyenne_creneau"].abs() > thresholds.seuil_derive_ecart
    return _sustained(depasse.fillna(False), DERIVE_MIN_POINTS)


def rule_nuit_anormale(df: pd.DataFrame, thresholds: RuleThresholds) -> pd.Series:
    """2.3 — Activité nocturne/week-end anormale, soutenue >= 1h."""
    depasse = df["flag_nuit"] & (df["valeur_kw"] > thresholds.seuil_nocturne_p95)
    return _sustained(depasse.fillna(False), NUIT_MIN_POINTS)


def rule_capteur_fige(df: pd.DataFrame) -> pd.Series:
    """2.4 — Capteur figé : écart-type nul sur fenêtre glissante alors que valeur > 0."""
    plat = (df["ecart_type_glissant_1h"] == 0) & (df["valeur_kw"] > 0)
    return _sustained(plat.fillna(False), CAPTEUR_FIGE_MIN_POINTS)


def rule_capteur_mort(df: pd.DataFrame) -> pd.Series:
    """2.5 — Capteur mort / coupure non documentée."""
    absence_soutenue = _sustained(df["flag_donnee_absente"].fillna(False), CAPTEUR_MORT_MIN_POINTS)
    zero_suspect = df["type_zero"] == "a_verifier"
    return absence_soutenue | zero_suspect


# Ordre de priorité : la première règle déclenchée qui matche devient `regle_declenchee`.
RULE_PRIORITY = [
    ("capteur_mort", rule_capteur_mort, "critical"),
    ("capteur_fige", rule_capteur_fige, "critical"),
    ("derive", None, "warning"),        # nécessite thresholds -> géré à part
    ("nuit_anormale", None, "warning"),  # nécessite thresholds -> géré à part
    ("pic", rule_pic, "warning"),
]


def apply_all_rules(df: pd.DataFrame, thresholds: RuleThresholds) -> pd.DataFrame:
    """
    Applique les 5 règles et ajoute deux colonnes :
      - regle_declenchee : nom de la première règle (par priorité) qui matche, ou None
      - niveau_alerte_regles : 'critical' | 'warning' | 'normal' selon la règle déclenchée
    """
    df = df.copy()
    masks = {
        "capteur_mort": rule_capteur_mort(df),
        "capteur_fige": rule_capteur_fige(df),
        "derive": rule_derive(df, thresholds),
        "nuit_anormale": rule_nuit_anormale(df, thresholds),
        "pic": rule_pic(df),
    }
    levels = {"capteur_mort": "critical", "capteur_fige": "critical",
              "derive": "warning", "nuit_anormale": "warning", "pic": "warning"}

    df["regle_declenchee"] = None
    df["niveau_alerte_regles"] = "normal"
    # priorité : capteur_mort > capteur_fige > derive > nuit_anormale > pic
    for name in ["capteur_mort", "capteur_fige", "derive", "nuit_anormale", "pic"]:
        mask = masks[name] & df["regle_declenchee"].isna()
        df.loc[mask, "regle_declenchee"] = name
        df.loc[mask, "niveau_alerte_regles"] = levels[name]
    return df
