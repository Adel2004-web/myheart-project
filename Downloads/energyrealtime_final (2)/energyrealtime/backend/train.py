"""
PB-07 — Script d'entraînement standalone du modèle Isolation Forest.

Usage :
    python train.py
    python train.py --dataset app/data/features_dataset.parquet --test-months 2

Pré-requis : avoir déjà exécuté POST /api/pipeline/run (PB-05) au moins une fois,
qui génère app/data/features_dataset.parquet et peuple fact_mesures.

Ce script :
  1. charge le dataset de features ;
  2. réserve les N derniers mois comme jeu de test (par défaut : 2 mois, PB-10) ;
  3. entraîne un Isolation Forest sur le train set ;
  4. calibre les règles métier (PB-08) sur le train set (pas de fuite de données) ;
  5. score l'ensemble du dataset (train + test) et détermine le niveau d'alerte final ;
  6. sauvegarde le modèle versionné + l'enregistre dans model_registry (le nouveau
     modèle devient 'actif', l'ancien est repassé 'inactif') ;
  7. persiste les résultats dans fact_resultats.
"""
from __future__ import annotations

import argparse
import os
import sys

import pandas as pd
from sqlalchemy import text

sys.path.insert(0, os.path.dirname(__file__))

from app.db import get_session  # noqa: E402
from app.model import save_model, train_isolation_forest  # noqa: E402
from app.rules import RuleThresholds  # noqa: E402
from app.scoring import combine_score_and_rules, get_capteur_id, persist_results  # noqa: E402

DEFAULT_DATASET = os.path.join(os.path.dirname(__file__), "app", "data", "features_dataset.parquet")


def split_train_test(df: pd.DataFrame, test_months: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    cutoff = df["horodatage"].max() - pd.DateOffset(months=test_months)
    train = df[df["horodatage"] < cutoff].reset_index(drop=True)
    test = df[df["horodatage"] >= cutoff].reset_index(drop=True)
    return train, test


def register_model(version: str, path: str, capteur_id: int) -> int:
    """Insère le modèle dans model_registry, l'active, et désactive les précédents."""
    with get_session() as session:
        session.execute(text("UPDATE model_registry SET statut = 'inactif' WHERE statut = 'actif'"))
        result = session.execute(
            text("""
                INSERT INTO model_registry (nom, version, chemin_fichier, statut)
                VALUES ('isolation_forest', :version, :path, 'actif')
                RETURNING model_id
            """),
            {"version": version, "path": path},
        )
        model_id = result.fetchone()[0]
    return model_id


def main():
    parser = argparse.ArgumentParser(description="Entraîne le modèle Isolation Forest (PB-07).")
    parser.add_argument("--dataset", default=DEFAULT_DATASET, help="Chemin du dataset de features (.parquet)")
    parser.add_argument("--test-months", type=int, default=2, help="Nombre de mois réservés au test (PB-10)")
    args = parser.parse_args()

    if not os.path.exists(args.dataset):
        print(f"ERREUR: dataset introuvable ({args.dataset}).")
        print("-> Lancez d'abord POST /api/pipeline/run (PB-05) pour le générer.")
        sys.exit(1)

    print(f"[1/6] Chargement du dataset : {args.dataset}")
    df = pd.read_parquet(args.dataset)
    print(f"      {len(df)} lignes, {df['horodatage'].min()} -> {df['horodatage'].max()}")

    print(f"[2/6] Split train / test (réserve les {args.test_months} derniers mois)")
    train, test = split_train_test(df, args.test_months)
    print(f"      train: {len(train)} lignes | test: {len(test)} lignes")

    print("[3/6] Entraînement Isolation Forest sur le train set")
    trained = train_isolation_forest(train)
    print(f"      version={trained.version} | n_échantillons entraînés={trained.n_train_samples}")

    print("[4/6] Calibration des règles métier (PB-08) sur le train set")
    thresholds = RuleThresholds.from_train_set(train)
    print(f"      seuil_nocturne_p95={thresholds.seuil_nocturne_p95:.1f} kW | "
          f"seuil_derive_ecart={thresholds.seuil_derive_ecart:.1f} kW")

    print("[5/6] Score + règles sur l'ensemble du dataset (train + test)")
    full_scored = combine_score_and_rules(df, trained, thresholds)
    print(full_scored["niveau_alerte"].value_counts().to_string())

    print("[6/6] Sauvegarde du modèle, enregistrement en base, persistance des résultats")
    model_path = save_model(trained)
    with get_session() as session:
        capteur_id = get_capteur_id(session)
    model_id = register_model(trained.version, model_path, capteur_id)
    n_inserted = persist_results(full_scored, capteur_id, model_id)

    print(f"\nOK — modèle sauvegardé : {model_path}")
    print(f"OK — model_id={model_id} (statut='actif' dans model_registry)")
    print(f"OK — {n_inserted} lignes insérées/mises à jour dans fact_resultats")
    print("\nProchaine étape : PB-10 (évaluation F1/precision/recall sur le test set, "
          "en s'appuyant sur les événements journalisés comme vérité terrain partielle).")


if __name__ == "__main__":
    main()
