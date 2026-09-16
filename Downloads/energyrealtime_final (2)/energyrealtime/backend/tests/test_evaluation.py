import pandas as pd

from app.evaluation import build_ground_truth, compute_metrics, evaluate, evaluate_episodes


def _scored_df():
    horodatage = pd.date_range("2024-08-01", periods=10, freq="10min")
    return pd.DataFrame({
        "horodatage": horodatage,
        "valeur_kw": [100.0] * 8 + [0.0, 0.0],
        "type_zero": [None] * 8 + ["a_verifier", "a_verifier"],
        "niveau_alerte": ["normal"] * 3 + ["warning"] * 2 + ["normal"] * 3 + ["critical", "critical"],
    })


def test_build_ground_truth_stricte_vs_large():
    df = _scored_df()
    df.loc[2, "type_zero"] = "coupure_documentee"
    stricte = build_ground_truth(df, "stricte")
    large = build_ground_truth(df, "large")
    assert stricte.sum() == 2   # seulement les 2 a_verifier
    assert large.sum() == 3     # + la coupure documentée


def test_compute_metrics_perfect_prediction():
    y_true = pd.Series([True, False, True, False])
    y_pred = pd.Series([True, False, True, False])
    m = compute_metrics(y_true, y_pred)
    assert m.precision == 1.0
    assert m.recall == 1.0
    assert m.f1 == 1.0


def test_compute_metrics_handles_zero_predictions():
    y_true = pd.Series([True, False])
    y_pred = pd.Series([False, False])
    m = compute_metrics(y_true, y_pred)
    assert m.precision == 0.0
    assert m.recall == 0.0
    assert m.f1 == 0.0


def test_evaluate_detects_true_anomaly_points():
    df = _scored_df()
    metrics = evaluate(df)
    assert metrics["n_points_evaluables"] == 10
    r = metrics["resultats"]["stricte"]["seuil_critical_uniquement"]
    assert r["tp"] == 2  # les 2 points a_verifier sont bien en 'critical'
    assert r["recall"] == 1.0


def test_evaluate_episodes_counts_contiguous_blocks():
    df = _scored_df()
    result = evaluate_episodes(df, gt_mode="stricte")
    assert result["n_vrais_episodes"] == 1       # les 2 points a_verifier sont contigus -> 1 épisode
    assert result["n_vrais_episodes_detectes"] == 1
    assert result["recall_episode"] == 1.0
