#!/bin/sh
# PB-16 — Sauvegarde automatique de PostgreSQL (pg_dump programmé).
# Boucle infinie : sauvegarde -> purge des anciennes sauvegardes -> pause.
set -eu

BACKUP_DIR="${BACKUP_DIR:-/backups}"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-7}"
INTERVAL_SECONDS="${BACKUP_INTERVAL_SECONDS:-86400}"  # 24h par défaut

mkdir -p "$BACKUP_DIR"

echo "[backup] démarré — intervalle=${INTERVAL_SECONDS}s, rétention=${RETENTION_DAYS}j, dossier=${BACKUP_DIR}"

while true; do
    timestamp=$(date -u +"%Y%m%dT%H%M%SZ")
    filename="${BACKUP_DIR}/energyrealtime_${timestamp}.sql.gz"

    echo "[backup] sauvegarde en cours -> ${filename}"
    if pg_dump -h "$PGHOST" -U "$PGUSER" -d "$PGDATABASE" | gzip > "$filename.tmp"; then
        mv "$filename.tmp" "$filename"
        size=$(du -h "$filename" | cut -f1)
        echo "[backup] OK (${size})"
    else
        echo "[backup] ÉCHEC de la sauvegarde — fichier partiel supprimé"
        rm -f "$filename.tmp"
    fi

    echo "[backup] purge des sauvegardes de plus de ${RETENTION_DAYS} jours"
    find "$BACKUP_DIR" -name "energyrealtime_*.sql.gz" -mtime "+${RETENTION_DAYS}" -delete

    echo "[backup] prochaine sauvegarde dans ${INTERVAL_SECONDS}s"
    sleep "$INTERVAL_SECONDS"
done
