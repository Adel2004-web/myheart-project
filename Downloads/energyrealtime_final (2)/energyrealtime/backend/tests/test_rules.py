import pandas as pd

from app.rules import RuleThresholds, apply_all_rules, rule_capteur_fige, rule_capteur_mort, rule_pic


def _base_df(n=10):
    horodatage = pd.date_range("2024-01-08 10:00", periods=n, freq="10min")  # lundi journée
    return pd.DataFrame({
        "horodatage": horodatage,
        "valeur_kw": [100.0] * n,
        "moyenne_glissante_1h": [100.0] * n,
        "ecart_type_glissant_1h": [5.0] * n,
        "delta_vs_moyenne_creneau": [0.0] * n,
        "flag_nuit": [False] * n,
        "flag_weekend": [False] * n,
        "flag_donnee_absente": [False] * n,
        "type_zero": [None] * n,
    })


def test_rule_pic_detects_large_deviation():
    df = _base_df()
    df.loc[3, "valeur_kw"] = 500.0  # écart >> 3 * ecart_type_glissant_1h (5.0)
    result = rule_pic(df)
    assert result.loc[3] == True
    assert result.drop(index=3).sum() == 0


def test_rule_capteur_fige_requires_sustained_flat_signal():
    df = _base_df()
    # écart-type nul sur seulement 1 point isolé -> ne doit pas déclencher (pas soutenu)
    df["ecart_type_glissant_1h"] = 5.0
    df.loc[3, "ecart_type_glissant_1h"] = 0.0
    assert rule_capteur_fige(df).sum() == 0

    # écart-type nul sur 3 points consécutifs -> doit déclencher
    df.loc[3:5, "ecart_type_glissant_1h"] = 0.0
    result = rule_capteur_fige(df)
    assert result.loc[3:5].all()


def test_rule_capteur_mort_flags_unverified_zero():
    df = _base_df()
    df.loc[2, "type_zero"] = "a_verifier"
    df.loc[6, "type_zero"] = "coupure_documentee"
    result = rule_capteur_mort(df)
    assert result.loc[2] == True
    assert result.loc[6] == False


def test_apply_all_rules_priority_capteur_mort_over_pic():
    df = _base_df()
    df.loc[3, "valeur_kw"] = 500.0
    df.loc[3, "type_zero"] = "a_verifier"  # déclenche aussi capteur_mort (priorité plus haute)
    thresholds = RuleThresholds(seuil_nocturne_p95=1e9, seuil_derive_ecart=1e9)
    result = apply_all_rules(df, thresholds)
    assert result.loc[3, "regle_declenchee"] == "capteur_mort"
    assert result.loc[3, "niveau_alerte_regles"] == "critical"
