#!/bin/bash
set -e

BACKUP_DIR="./backups"
DB_CONTAINER="ad_scheduler_db"
DB_USER="postgres"
DB_NAME="telegram_scheduler"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="$BACKUP_DIR/db_backup_$TIMESTAMP.sql.gz"

mkdir -p "$BACKUP_DIR"

echo "Starting database backup of $DB_NAME from $DB_CONTAINER container..."
docker compose exec -T db pg_dump -U "$DB_USER" "$DB_NAME" | gzip > "$BACKUP_FILE"

echo "Backup completed successfully! Location: $BACKUP_FILE"
