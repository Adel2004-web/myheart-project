"""
PB-09 — CLI de gestion des versions de modèle (liste, activation / rollback).

Usage :
    python manage_models.py list
    python manage_models.py activate --version 20260708_233219
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from app.registry import activate_model, list_models  # noqa: E402


def cmd_list(_args):
    models = list_models()
    if not models:
        print("Aucun modèle enregistré.")
        return
    print(f"{'STATUT':<10} {'VERSION':<18} {'ENTRAÎNÉ LE':<22} {'MÉTRIQUES'}")
    for m in models:
        metriques = m.metriques if m.metriques else "—"
        marker = "* actif" if m.statut == "actif" else "  inactif"
        print(f"{marker:<10} {m.version:<18} {m.date_entrainement:<22} {metriques}")


def cmd_activate(args):
    model = activate_model(args.version)
    print(f"OK — modèle '{model.version}' (model_id={model.model_id}) est maintenant actif.")


def main():
    parser = argparse.ArgumentParser(description="Gestion des versions de modèle (PB-09).")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="Liste tous les modèles enregistrés").set_defaults(func=cmd_list)

    p_activate = sub.add_parser("activate", help="Active une version donnée (rollback possible)")
    p_activate.add_argument("--version", required=True)
    p_activate.set_defaults(func=cmd_activate)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
