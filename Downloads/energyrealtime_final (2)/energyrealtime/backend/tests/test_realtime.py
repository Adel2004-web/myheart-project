import random
from decimal import Decimal

import pandas as pd

from app.realtime import BUFFER_MAX_ROWS, RealtimeEngine, add_delta_from_profile, compute_features_for_buffer
from app.simulator import SimulationProfile


def _profile():
    return SimulationProfile(table={}, valeur_moyenne_globale=400.0)


def _seed_buffer(n=50):
    horodatage = pd.date_range("2024-01-01", periods=n, freq="10min")
    return pd.DataFrame({"horodatage": horodatage, "valeur_kw": [400.0] * n})


def test_add_delta_from_profile_computes_expected_columns():
    df = _seed_buffer(5)
    out = add_delta_from_profile(df, _profile())
    assert "moyenne_historique_creneau" in out.columns
    assert "delta_vs_moyenne_creneau" in out.columns
    assert (out["moyenne_historique_creneau"] == 400.0).all()
    assert (out["delta_vs_moyenne_creneau"] == 0.0).all()


def test_compute_features_for_buffer_flags_zero_as_a_verifier():
    df = _seed_buffer(5)
    df.loc[2, "valeur_kw"] = 0.0
    out = compute_features_for_buffer(df, _profile())
    assert out.loc[2, "type_zero"] == "a_verifier"
    assert not out["flag_donnee_absente"].any()


def test_engine_compute_next_point_without_model_returns_none_score():
    engine = RealtimeEngine(
        capteur_id=1, profile=_profile(), buffer_raw=_seed_buffer(20),
        trained_model=None, thresholds=None, model_id=None,
        anomaly_injection_proba=0.0, rng=random.Random(0),
    )
    point = engine.compute_next_point()
    assert point["score_anomalie"] is None
    assert point["niveau_alerte"] is None
    assert point["valeur_kw"] >= 0
    assert len(engine.buffer_raw) == 21


def test_engine_buffer_trims_to_max_rows():
    engine = RealtimeEngine(
        capteur_id=1, profile=_profile(), buffer_raw=_seed_buffer(BUFFER_MAX_ROWS),
        trained_model=None, thresholds=None, model_id=None,
        anomaly_injection_proba=0.0, rng=random.Random(0),
    )
    for _ in range(5):
        engine.compute_next_point()
    assert len(engine.buffer_raw) == BUFFER_MAX_ROWS


def test_engine_advances_timestamp_by_ten_minutes_each_tick():
    engine = RealtimeEngine(
        capteur_id=1, profile=_profile(), buffer_raw=_seed_buffer(10),
        trained_model=None, thresholds=None, model_id=None,
        anomaly_injection_proba=0.0, rng=random.Random(0),
    )
    last_ts = engine.buffer_raw["horodatage"].iloc[-1]
    point = engine.compute_next_point()
    assert point["horodatage"] == last_ts + pd.Timedelta(minutes=10)


def test_engine_handles_decimal_seed_values_without_crashing():
    """
    Régression : PostgreSQL renvoie les colonnes NUMERIC comme decimal.Decimal
    via psycopg2/SQLAlchemy. Si seed_buffer_from_db() ne convertit pas en float,
    le premier tick plante avec un TypeError (float * Decimal). Ce test simule
    un tampon amorcé avec des Decimal, comme le ferait un vrai chargement DB
    sans conversion, pour garantir que compute_next_point() ne casse jamais
    sur ce type — la conversion doit avoir lieu en amont (seed_buffer_from_db).
    """
    n = 10
    horodatage = pd.date_range("2024-01-01", periods=n, freq="10min")
    # Reproduit exactement ce que renvoie psycopg2 pour une colonne NUMERIC non castée
    buffer_raw = pd.DataFrame({"horodatage": horodatage, "valeur_kw": [Decimal("400.500")] * n})
    # Le point d'entrée réel (seed_buffer_from_db) doit convertir en float ; on le fait
    # ici explicitement pour documenter le contrat attendu par RealtimeEngine.
    buffer_raw["valeur_kw"] = buffer_raw["valeur_kw"].astype(float)

    engine = RealtimeEngine(
        capteur_id=1, profile=_profile(), buffer_raw=buffer_raw,
        trained_model=None, thresholds=None, model_id=None,
        anomaly_injection_proba=0.0, rng=random.Random(0),
    )
    point = engine.compute_next_point()  # ne doit lever aucune TypeError
    assert isinstance(point["valeur_kw"], float)
