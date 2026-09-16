import numpy as np
import pandas as pd

from app.model import MODEL_FEATURE_COLUMNS, score_dataframe, train_isolation_forest


def _synthetic_features(n=300, seed=0):
    rng = np.random.default_rng(seed)
    horodatage = pd.date_range("2024-01-01", periods=n, freq="10min")
    base = 100 + 10 * rng.standard_normal(n)
    df = pd.DataFrame({"horodatage": horodatage, "valeur_kw": base})
    for col in MODEL_FEATURE_COLUMNS:
        if col not in df.columns:
            df[col] = base + rng.standard_normal(n)
    return df


def test_train_isolation_forest_returns_fitted_model():
    df = _synthetic_features()
    trained = train_isolation_forest(df)
    assert trained.n_train_samples == len(df)
    assert trained.score_max >= trained.score_min


def test_score_dataframe_returns_values_in_unit_interval():
    df = _synthetic_features()
    trained = train_isolation_forest(df)
    scores = score_dataframe(trained, df)
    assert scores.notna().all()
    assert (scores >= 0).all() and (scores <= 1).all()


def test_score_dataframe_handles_missing_features_gracefully():
    df = _synthetic_features()
    trained = train_isolation_forest(df)
    df_with_gap = df.copy()
    df_with_gap.loc[0, "valeur_kw"] = np.nan
    scores = score_dataframe(trained, df_with_gap)
    assert pd.isna(scores.loc[0])
    assert scores.loc[1:].notna().all()
