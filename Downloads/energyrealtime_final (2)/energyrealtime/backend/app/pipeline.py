"""
PB-05 — Orchestration : nettoyage -> feature engineering -> persistance.

Ce module est appelé par l'endpoint POST /api/pipeline/run (voir main.py).
Il :
  1. nettoie le fichier de courbe de charge fourni ;
  2. calcule les features (PB-05) ;
  3. insère les mesures réelles (valeur non nulle) dans `fact_mesures` ;
  4. sauvegarde le dataset de features sur disque pour l'entraînement du modèle (PB-07).
"""
from __future__ import annotations

import os

import pandas as pd
from sqlalchemy import text

from app.data_cleaning import clean_courbe_charge
from app.db import get_session
from app.features import FEATURE_COLUMNS, build_features

FEATURES_OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "data")
FEATURES_OUTPUT_PATH = os.path.join(FEATURES_OUTPUT_DIR, "features_dataset.parquet")


def get_default_capteur_id(session) -> int:
    """Récupère le capteur seedé par PB-04 ('Canal 1'). Lève une erreur explicite sinon."""
    row = session.execute(
        text("SELECT capteur_id FROM dim_capteur WHERE nom = :nom LIMIT 1"),
        {"nom": "Canal 1"},
    ).fetchone()
    if row is None:
        raise ValueError("Aucun capteur 'Canal 1' trouvé — vérifier le seed PB-04 (dim_capteur).")
    return row[0]


def persist_raw_measures(df: pd.DataFrame, capteur_id: int) -> int:
    """
    Insère dans fact_mesures uniquement les points réellement mesurés
    (valeur_kw non nulle) ; ignore les doublons (capteur_id, horodatage).
    Retourne le nombre de lignes effectivement insérées.
    """
    to_insert = df.loc[df["valeur_kw"].notna(), ["horodatage", "valeur_kw"]].copy()
    if to_insert.empty:
        return 0

    records = [
        {"capteur_id": capteur_id, "horodatage": row.horodatage.to_pydatetime(), "valeur": float(row.valeur_kw)}
        for row in to_insert.itertuples(index=False)
    ]

    insert_sql = text("""
        INSERT INTO fact_mesures (capteur_id, horodatage, valeur, source)
        VALUES (:capteur_id, :horodatage, :valeur, 'import')
        ON CONFLICT (capteur_id, horodatage) DO NOTHING
    """)

    inserted = 0
    batch_size = 5000
    with get_session() as session:
        for i in range(0, len(records), batch_size):
            batch = records[i:i + batch_size]
            result = session.execute(insert_sql, batch)
            inserted += result.rowcount if result.rowcount and result.rowcount > 0 else 0

    return inserted


def save_features_dataset(df_features: pd.DataFrame, path: str = FEATURES_OUTPUT_PATH) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    df_features[FEATURE_COLUMNS].to_parquet(path, index=False)
    return path


def run_pipeline(source_path: str) -> dict:
    """Point d'entrée principal : exécute PB-05 de bout en bout et retourne un résumé."""
    df_clean, report = clean_courbe_charge(source_path)
    df_features = build_features(df_clean)

    with get_session() as session:
        capteur_id = get_default_capteur_id(session)

    n_inserted = persist_raw_measures(df_clean, capteur_id)
    output_path = save_features_dataset(df_features)

    summary = report.to_dict()
    summary.update({
        "capteur_id": capteur_id,
        "n_mesures_inserees": n_inserted,
        "dataset_features_path": output_path,
        "n_colonnes_features": len(FEATURE_COLUMNS),
    })
    return summary
