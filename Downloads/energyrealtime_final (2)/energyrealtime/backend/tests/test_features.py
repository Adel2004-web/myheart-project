import numpy as np
import pandas as pd

from app.features import add_lag_features, add_rolling_features, add_time_flags


def _sample_df(n=20):
    horodatage = pd.date_range("2024-01-01 00:00", periods=n, freq="10min")
    valeur = np.linspace(100, 200, n)
    return pd.DataFrame({"horodatage": horodatage, "valeur_kw": valeur})


def test_add_time_flags_marks_night_and_weekend():
    df = pd.DataFrame({
        "horodatage": pd.to_datetime([
            "2024-01-06 23:00",  # samedi nuit
            "2024-01-08 10:00",  # lundi journée
        ]),
        "valeur_kw": [10.0, 20.0],
    })
    out = add_time_flags(df)
    assert out.loc[0, "flag_nuit"] == True
    assert out.loc[0, "flag_weekend"] == True
    assert out.loc[1, "flag_nuit"] == False
    assert out.loc[1, "flag_weekend"] == False


def test_add_rolling_features_produces_expected_columns():
    df = _sample_df()
    out = add_rolling_features(df)
    for col in ["moyenne_glissante_1h", "moyenne_glissante_6h", "moyenne_glissante_24h"]:
        assert col in out.columns
        assert out[col].notna().all()  # min_periods=1 -> jamais de NaN sauf valeur source manquante


def test_add_lag_features_shifts_correctly():
    df = _sample_df()
    out = add_lag_features(df)
    # lag_10min à l'index 1 doit correspondre à la valeur de l'index 0
    assert out.loc[1, "lag_10min"] == df.loc[0, "valeur_kw"]
    # les tout premiers points n'ont pas de lag disponible
    assert pd.isna(out.loc[0, "lag_10min"])
