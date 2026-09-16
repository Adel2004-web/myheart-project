#!/bin/sh
# PB-16 — Restauration d'une sauvegarde PostgreSQL.
#
# Usage (depuis l'hôte) :
#   docker-compose exec backup sh /restore.sh /backups/energyrealtime_20260101T000000Z.sql.gz
#
# ATTENTION : écrase les données actuelles de la base cible.
set -eu

if [ $# -ne 1 ]; then
    echo "Usage : restore.sh <chemin_vers_sauvegarde.sql.gz>"
    exit 1
fi

BACKUP_FILE="$1"

if [ ! -f "$BACKUP_FILE" ]; then
    echo "Fichier introuvable : $BACKUP_FILE"
    exit 1
fi

echo "Restauration de $BACKUP_FILE vers ${PGDATABASE} — appuyez sur Entrée pour confirmer, Ctrl+C pour annuler."
read -r _

gunzip -c "$BACKUP_FILE" | psql -h "$PGHOST" -U "$PGUSER" -d "$PGDATABASE"

echo "Restauration terminée."
