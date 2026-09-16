"""
PB-08 — Combinaison du score du modèle (PB-07) et des règles métier (PB-08)
en un niveau d'alerte final, puis persistance dans fact_resultats.
"""
from __future__ import annotations

import pandas as pd
from sqlalchemy import text

from app.db import get_session
from app.model import TrainedModel, score_dataframe
from app.rules import RuleThresholds, apply_all_rules

# Seuils de combinaison score <-> règles métier (recalibrés en PB-10, cf. app/rules.py
# pour le détail de la démarche : F1 point-par-point porté de ~0.015 à ~0.56)
SEUIL_SCORE_CRITICAL = 0.99  # un score quasi-maximal suffit à passer en critical
SEUIL_SCORE_WARNING = 0.95   # un score élevé + une règle 'warning' -> escalade en critical


def _niveau_final(regle_niveau: str, score: float) -> str:
    if regle_niveau == "critical":
        return "critical"
    if regle_niveau == "warning":
        return "critical" if pd.notna(score) and score >= SEUIL_SCORE_WARNING else "warning"
    if pd.notna(score) and score >= SEUIL_SCORE_CRITICAL:
        return "warning"
    return "normal"


def combine_score_and_rules(df: pd.DataFrame, trained: TrainedModel, thresholds: RuleThresholds) -> pd.DataFrame:
    """
    Ajoute au DataFrame de features :
      - score_anomalie        : score du modèle normalisé [0, 1]
      - regle_declenchee      : règle métier prioritaire déclenchée (ou None)
      - niveau_alerte         : niveau final combiné ('normal' | 'warning' | 'critical')
    """
    df = apply_all_rules(df, thresholds)
    df["score_anomalie"] = score_dataframe(trained, df)
    df["niveau_alerte"] = df.apply(
        lambda row: _niveau_final(row["niveau_alerte_regles"], row["score_anomalie"]), axis=1
    )
    return df


def get_capteur_id(session, nom: str = "Canal 1") -> int:
    row = session.execute(
        text("SELECT capteur_id FROM dim_capteur WHERE nom = :nom LIMIT 1"),
        {"nom": nom},
    ).fetchone()
    if row is None:
        raise ValueError(f"Capteur '{nom}' introuvable — vérifier le seed PB-04.")
    return row[0]


def persist_results(df: pd.DataFrame, capteur_id: int, model_id: int) -> int:
    """
    Insère les résultats (score + niveau d'alerte) dans fact_resultats, en
    retrouvant le mesure_id correspondant par (capteur_id, horodatage).
    Les points sans mesure réelle (flag_donnee_absente) n'ont pas de mesure_id -> ignorés.
    """
    to_insert = df.dropna(subset=["valeur_kw"]).copy()
    if to_insert.empty:
        return 0

    insert_sql = text("""
        INSERT INTO fact_resultats (mesure_id, model_id, score_anomalie, niveau_alerte, regle_declenchee)
        SELECT m.mesure_id, :model_id, :score_anomalie, :niveau_alerte, :regle_declenchee
        FROM fact_mesures m
        WHERE m.capteur_id = :capteur_id AND m.horodatage = :horodatage
        ON CONFLICT (mesure_id) DO UPDATE SET
            model_id = EXCLUDED.model_id,
            score_anomalie = EXCLUDED.score_anomalie,
            niveau_alerte = EXCLUDED.niveau_alerte,
            regle_declenchee = EXCLUDED.regle_declenchee
    """)

    records = [
        {
            "capteur_id": capteur_id,
            "horodatage": row.horodatage.to_pydatetime(),
            "model_id": model_id,
            "score_anomalie": None if pd.isna(row.score_anomalie) else float(row.score_anomalie),
            "niveau_alerte": row.niveau_alerte,
            "regle_declenchee": row.regle_declenchee,
        }
        for row in to_insert.itertuples(index=False)
    ]

    inserted = 0
    batch_size = 5000
    with get_session() as session:
        for i in range(0, len(records), batch_size):
            batch = records[i:i + batch_size]
            result = session.execute(insert_sql, batch)
            inserted += result.rowcount if result.rowcount and result.rowcount > 0 else 0

    return inserted
