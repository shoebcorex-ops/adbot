#!/bin/bash
set -e
BACKUP_DIR="./backups"
DB_CONTAINER="telegram_ad_scheduler_db"
DB_USER="postgres"
DB_NAME="telegram_scheduler"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
mkdir -p "$BACKUP_DIR"

echo "Running backup..."
docker exec -t "$DB_CONTAINER" pg_dump -U "$DB_USER" "$DB_NAME" | gzip > "$BACKUP_DIR/backup_$TIMESTAMP.sql.gz"
echo "Backup successfully stored inside $BACKUP_DIR/backup_$TIMESTAMP.sql.gz"
