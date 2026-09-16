"""Utilitaires de sérialisation partagés entre les 3 services (data/analytics/alerts)."""
from __future__ import annotations


def row_to_point(r) -> dict:
    return {
        "horodatage": r.horodatage.isoformat(),
        "valeur_kw": float(r.valeur),
        "score_anomalie": float(r.score_anomalie) if r.score_anomalie is not None else None,
        "niveau_alerte": r.niveau_alerte,
        "regle_declenchee": r.regle_declenchee,
    }
