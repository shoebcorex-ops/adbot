#!/bin/bash
set -e
DB_CONTAINER="telegram_ad_scheduler_db"
DB_USER="postgres"
DB_NAME="telegram_scheduler"

if [ -z "$1" ]; then
    echo "Usage: $0 <backup_file.sql.gz>"
    exit 1
fi

echo "Warning: Overwriting DB. Proceed? (y/N)"
read -r res
if [[ "$res" =~ ^([yY])$ ]]; then
    gunzip -c "$1" | docker exec -i "$DB_CONTAINER" psql -U "$DB_USER" -d "$DB_NAME"
    echo "Restore completed successfully."
fi
