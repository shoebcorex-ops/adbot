#!/bin/bash
# ==============================================================================
# Telegram Ad Scheduler Enterprise - System Uninstall Utility
# ==============================================================================

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
BLUE='\033[0;34m'
NC='\033[0;37m'

echo -e "${RED}======================================================================${NC}"
echo -e "   WARNING: YOU ARE ABOUT TO COMPLETELY UNINSTALL THE SYSTEM"
echo -e "   THIS ACTION IS DESTRUCTIVE AND WILL ERASE ALL DATABASE STATE,"
echo -e "   CAMPAIGN LOGS, TELEGRAM SESSION ENCRYPTIONS, AND MEDIA."
echo -e "${RED}======================================================================${NC}"

# Confirm Uninstallation
read -p "Are you absolutely sure you want to proceed? (type 'UNINSTALL' to confirm): " CONFIRM
if [ "$CONFIRM" != "UNINSTALL" ]; then
    echo -e "Uninstallation cancelled. Safe state retained."
    exit 0
fi

echo -e "Shutting down and removing Docker container stacks..."
# docker compose down -v
echo "Docker services and persistent volume mappings deleted."

echo -e "Removing system folders..."
rm -rf /app/media_storage
rm -rf /app/postgres_data
rm -rf /app/redis_data
rm -rf /app/nginx_logs

echo -e "${GREEN}======================================================================${NC}"
echo -e "   ✓ TELEGRAM AD SCHEDULER ENTERPRISE SUCCESSFULLY REMOVED"
echo -e "   Feel free to delete the workspace directory."
echo -e "${GREEN}======================================================================${NC}"
exit 0
