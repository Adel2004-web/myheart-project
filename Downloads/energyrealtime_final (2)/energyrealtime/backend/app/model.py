"""
PB-07 — Entraînement et versioning du modèle Isolation Forest.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

MODEL_FEATURE_COLUMNS = [
    "valeur_kw",
    "moyenne_glissante_1h", "ecart_type_glissant_1h",
    "moyenne_glissante_6h", "ecart_type_glissant_6h",
    "moyenne_glissante_24h", "ecart_type_glissant_24h",
    "lag_10min", "lag_24h", "lag_7j",
    "delta_vs_moyenne_creneau",
]

MODELS_DIR = os.path.join(os.path.dirname(__file__), "data", "models")

CONTAMINATION = 0.02  # proportion attendue d'anomalies (hypothèse de départ, affinable en PB-10)
N_ESTIMATORS = 200
RANDOM_STATE = 42


@dataclass
class TrainedModel:
    model: IsolationForest
    version: str
    feature_columns: list[str]
    n_train_samples: int
    score_min: float  # bornes observées sur le train, pour normaliser le score en [0,1]
    score_max: float


def make_version() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


def prepare_training_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Sélectionne les features numériques et retire les lignes incomplètes (NaN)."""
    return df.dropna(subset=MODEL_FEATURE_COLUMNS)[MODEL_FEATURE_COLUMNS]


def train_isolation_forest(df_train: pd.DataFrame) -> TrainedModel:
    X = prepare_training_matrix(df_train)
    if len(X) == 0:
        raise ValueError("Aucune ligne exploitable pour l'entraînement (toutes NaN sur les features).")

    model = IsolationForest(
        n_estimators=N_ESTIMATORS,
        contamination=CONTAMINATION,
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )
    model.fit(X)

    raw_scores = -model.score_samples(X)  # score_samples: plus haut = plus normal -> on inverse
    return TrainedModel(
        model=model,
        version=make_version(),
        feature_columns=MODEL_FEATURE_COLUMNS,
        n_train_samples=len(X),
        score_min=float(raw_scores.min()),
        score_max=float(raw_scores.max()),
    )


def score_dataframe(trained: TrainedModel, df: pd.DataFrame) -> pd.Series:
    """
    Calcule un score d'anomalie normalisé dans [0, 1] pour chaque ligne de df
    (NaN pour les lignes dont les features sont incomplètes -> non scorables).
    """
    mask_valid = df[trained.feature_columns].notna().all(axis=1)
    scores = pd.Series(np.nan, index=df.index, dtype=float)

    if mask_valid.any():
        X = df.loc[mask_valid, trained.feature_columns]
        raw = -trained.model.score_samples(X)
        span = max(trained.score_max - trained.score_min, 1e-9)
        normalized = np.clip((raw - trained.score_min) / span, 0.0, 1.0)
        scores.loc[mask_valid] = normalized

    return scores


def save_model(trained: TrainedModel) -> str:
    os.makedirs(MODELS_DIR, exist_ok=True)
    path = os.path.join(MODELS_DIR, f"isolation_forest_{trained.version}.pkl")
    joblib.dump({
        "model": trained.model,
        "feature_columns": trained.feature_columns,
        "score_min": trained.score_min,
        "score_max": trained.score_max,
        "version": trained.version,
    }, path)
    return path


def load_model(path: str) -> TrainedModel:
    payload = joblib.load(path)
    return TrainedModel(
        model=payload["model"],
        version=payload["version"],
        feature_columns=payload["feature_columns"],
        n_train_samples=-1,
        score_min=payload["score_min"],
        score_max=payload["score_max"],
    )
