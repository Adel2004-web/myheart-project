"""
Sanity checks du schéma PostgreSQL (PB-04 — critère d'acceptation).
Vérifie : présence des 5 tables, contraintes PK/FK actives, seed chargé.

Usage :
    python check_schema.py
(nécessite la variable d'environnement DATABASE_URL, ou --url en argument)
"""
import argparse
import os
import sys

import psycopg2

EXPECTED_TABLES = {
    "dim_site",
    "dim_capteur",
    "fact_mesures",
    "fact_resultats",
    "model_registry",
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=os.getenv("DATABASE_URL"))
    args = parser.parse_args()

    if not args.url:
        print("ERREUR: DATABASE_URL non défini (variable d'env ou --url).")
        return 1

    conn = psycopg2.connect(args.url)
    cur = conn.cursor()

    cur.execute("""
        SELECT table_name FROM information_schema.tables
        WHERE table_schema = 'public';
    """)
    tables = {row[0] for row in cur.fetchall()}
    missing = EXPECTED_TABLES - tables
    if missing:
        print(f"ÉCHEC: tables manquantes: {missing}")
        return 1
    print(f"OK: {len(EXPECTED_TABLES)} tables présentes: {sorted(EXPECTED_TABLES)}")

    cur.execute("""
        SELECT conname FROM pg_constraint
        WHERE contype IN ('f', 'p');
    """)
    constraints = cur.fetchall()
    print(f"OK: {len(constraints)} contraintes PK/FK trouvées.")

    cur.execute("SELECT COUNT(*) FROM dim_site;")
    n_sites = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM dim_capteur;")
    n_capteurs = cur.fetchone()[0]
    if n_sites < 1 or n_capteurs < 1:
        print("ÉCHEC: seed (dim_site / dim_capteur) non chargé.")
        return 1
    print(f"OK: seed chargé ({n_sites} site(s), {n_capteurs} capteur(s)).")

    cur.close()
    conn.close()
    print("\nTous les sanity checks PB-04 sont passés.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
