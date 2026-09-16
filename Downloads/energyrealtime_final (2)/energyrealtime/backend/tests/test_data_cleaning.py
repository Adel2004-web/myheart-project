import pandas as pd

from app.data_cleaning import qualify_zero_values, reindex_to_full_calendar


def _sample_series():
    horodatage = pd.date_range("2024-01-01 00:00", periods=6, freq="10min")
    return pd.DataFrame({
        "horodatage": horodatage,
        "valeur_kw": [100.0, 0.0, 90.0, 0.0, 80.0, 70.0],
        "evenement_brut": [None, "Perte d'alimentation", None, None, None, None],
    })


def test_reindex_flags_missing_points_without_filling_values():
    df = _sample_series()
    # on retire artificiellement un point pour simuler un trou
    df = df.drop(index=2).reset_index(drop=True)

    full = reindex_to_full_calendar(df)

    assert len(full) == 6  # calendrier théorique reconstruit
    missing_rows = full[full["flag_donnee_absente"]]
    assert len(missing_rows) == 1
    # la valeur manquante reste NaN, jamais interpolée
    assert missing_rows["valeur_kw"].isna().all()


def test_qualify_zero_values_distinguishes_documented_vs_unverified():
    df = _sample_series()
    event_ts = pd.DatetimeIndex(df.loc[df["evenement_brut"].notna(), "horodatage"])

    qualified = qualify_zero_values(df, event_ts)

    zero_rows = qualified[qualified["valeur_kw"] == 0]
    assert len(zero_rows) == 2
    # le zéro à 00:10 est proche d'un événement journalisé -> documenté
    assert qualified.loc[1, "type_zero"] == "coupure_documentee"
    # le zéro à 00:30 n'a aucun événement associé -> à vérifier
    assert qualified.loc[3, "type_zero"] == "a_verifier"
