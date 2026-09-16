import random
from datetime import datetime

from app.simulator import SimulationProfile, generate_next_value, initial_value


def _profile():
    return SimulationProfile(table={(10, 0, False): (500.0, 40.0)}, valeur_moyenne_globale=450.0)


def test_initial_value_uses_profile_mean():
    profile = _profile()
    ts = datetime(2024, 1, 8, 10, 0)  # lundi 10h -> clé exacte du profil
    assert initial_value(profile, ts) == 500.0


def test_generate_next_value_stays_non_negative():
    profile = _profile()
    rng = random.Random(0)
    ts = datetime(2024, 1, 8, 10, 0)
    value, anomaly = generate_next_value(0.0, ts, profile, rng, anomaly_injection_proba=0.0)
    assert value >= 0.0
    assert anomaly is None


def test_generate_next_value_reverts_toward_profile_mean_over_time():
    profile = _profile()
    rng = random.Random(1)
    ts = datetime(2024, 1, 8, 10, 0)
    value = 0.0  # très loin de la moyenne du créneau (500)
    for _ in range(200):
        value, _ = generate_next_value(value, ts, profile, rng, anomaly_injection_proba=0.0)
    # après suffisamment d'itérations, la valeur doit s'être rapprochée de la moyenne du créneau
    assert abs(value - 500.0) < 100.0


def test_generate_next_value_can_inject_coupure():
    profile = _profile()
    rng = random.Random(2)
    ts = datetime(2024, 1, 8, 10, 0)
    found_coupure = False
    value = 500.0
    for _ in range(500):
        value, anomaly = generate_next_value(value, ts, profile, rng, anomaly_injection_proba=0.3)
        if anomaly == "coupure":
            found_coupure = True
            assert value == 0.0
            break
    assert found_coupure


def test_stats_for_falls_back_to_global_mean_for_unknown_creneau():
    profile = _profile()
    ts = datetime(2024, 6, 15, 3, 20)  # créneau absent de la table
    mean, _ = profile.stats_for(ts)
    assert mean == profile.valeur_moyenne_globale
