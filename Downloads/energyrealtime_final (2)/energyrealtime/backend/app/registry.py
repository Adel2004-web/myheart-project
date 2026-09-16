"""
PB-09 — Gestion du cycle de vie des modèles dans model_registry.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

from sqlalchemy import text

from app.db import get_session


@dataclass
class ModelInfo:
    model_id: int
    nom: str
    version: str
    chemin_fichier: str
    statut: str
    date_entrainement: str
    metriques: dict | None


def list_models() -> list[ModelInfo]:
    with get_session() as session:
        rows = session.execute(text("""
            SELECT model_id, nom, version, chemin_fichier, statut, date_entrainement, metriques
            FROM model_registry
            ORDER BY date_entrainement DESC
        """)).fetchall()
    return [
        ModelInfo(
            model_id=r[0], nom=r[1], version=r[2], chemin_fichier=r[3],
            statut=r[4], date_entrainement=str(r[5]), metriques=r[6],
        )
        for r in rows
    ]


def get_active_model() -> ModelInfo | None:
    with get_session() as session:
        row = session.execute(text("""
            SELECT model_id, nom, version, chemin_fichier, statut, date_entrainement, metriques
            FROM model_registry WHERE statut = 'actif'
            ORDER BY date_entrainement DESC LIMIT 1
        """)).fetchone()
    if row is None:
        return None
    return ModelInfo(
        model_id=row[0], nom=row[1], version=row[2], chemin_fichier=row[3],
        statut=row[4], date_entrainement=str(row[5]), metriques=row[6],
    )


def activate_model(version: str) -> ModelInfo:
    """Active le modèle `version` et désactive tous les autres (rollback inclus)."""
    with get_session() as session:
        session.execute(text("UPDATE model_registry SET statut = 'inactif' WHERE statut = 'actif'"))
        result = session.execute(
            text("UPDATE model_registry SET statut = 'actif' WHERE version = :version RETURNING model_id"),
            {"version": version},
        )
        row = result.fetchone()
        if row is None:
            raise ValueError(f"Version '{version}' introuvable dans model_registry.")
    model = get_active_model()
    assert model is not None
    return model


def save_metrics(model_id: int, metriques: dict) -> None:
    with get_session() as session:
        session.execute(
            text("UPDATE model_registry SET metriques = :metriques WHERE model_id = :model_id"),
            {"metriques": json.dumps(metriques), "model_id": model_id},
        )
