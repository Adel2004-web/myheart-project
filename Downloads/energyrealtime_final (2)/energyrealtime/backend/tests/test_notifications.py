import pandas as pd

from app.notifications import AlertDeduplicator, build_alert_message


def _point(niveau="critical", horodatage=None, **overrides):
    base = {
        "horodatage": horodatage or pd.Timestamp("2024-09-06 10:00:00"),
        "valeur_kw": 0.0,
        "score_anomalie": 0.95,
        "niveau_alerte": niveau,
        "regle_declenchee": "capteur_mort",
        "anomaly_injected": None,
    }
    base.update(overrides)
    return base


def test_build_alert_message_includes_key_fields():
    point = _point()
    message = build_alert_message(point, capteur_nom="Canal 1")
    assert "Canal 1" in message
    assert "capteur_mort" in message
    assert "0.95" in message
    assert "0.0 kW" in message


def test_build_alert_message_handles_missing_score():
    point = _point(score_anomalie=None, regle_declenchee=None)
    message = build_alert_message(point)
    assert "n/a" in message
    assert "score du modèle" in message


def test_build_alert_message_tags_demo_anomalies():
    point = _point(anomaly_injected="coupure")
    message = build_alert_message(point)
    assert "démo: coupure" in message


def test_deduplicator_notifies_on_rising_edge_only():
    dedup = AlertDeduplicator()
    t0 = pd.Timestamp("2024-09-06 10:00:00")

    assert dedup.should_notify("normal", t0) is False
    assert dedup.should_notify("critical", t0 + pd.Timedelta(minutes=10)) is True
    # reste 'critical' au tick suivant -> pas de nouvelle notification (pas de front montant)
    assert dedup.should_notify("critical", t0 + pd.Timedelta(minutes=20)) is False


def test_deduplicator_respects_cooldown_even_across_transitions():
    dedup = AlertDeduplicator()
    t0 = pd.Timestamp("2024-09-06 10:00:00")

    assert dedup.should_notify("critical", t0) is True
    # retombe à normal puis re-critical très vite (flapping) -> toujours dans le cooldown
    assert dedup.should_notify("normal", t0 + pd.Timedelta(minutes=5)) is False
    assert dedup.should_notify("critical", t0 + pd.Timedelta(minutes=10)) is False
    # au-delà du cooldown (30 min), une nouvelle transition montante renotifie
    assert dedup.should_notify("normal", t0 + pd.Timedelta(minutes=35)) is False
    assert dedup.should_notify("critical", t0 + pd.Timedelta(minutes=40)) is True


def test_deduplicator_never_notifies_for_warning_level():
    dedup = AlertDeduplicator()
    t0 = pd.Timestamp("2024-09-06 10:00:00")
    assert dedup.should_notify("warning", t0) is False
    assert dedup.should_notify("warning", t0 + pd.Timedelta(minutes=40)) is False
