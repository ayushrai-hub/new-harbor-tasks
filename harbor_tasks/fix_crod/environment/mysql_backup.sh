#!/bin/sh

# Fixed MySQL backup script with proper error handling and cron compatibility

# Exit on error and undefined variables
set -eu
set -o pipefail

# Set basic paths
BACKUP_DIR="/backups/mysql"
LOG_DIR="/var/log/mysql-backup"
LOCK_FILE="/tmp/mysql-backup.lock"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/backup_$DATE.sql.gz"

# Ensure directories exist with proper permissions
mkdir -p "$BACKUP_DIR"
mkdir -p "$LOG_DIR"

# Acquire exclusive lock to prevent concurrent executions
exec 3>"$LOCK_FILE"
flock -x 3

# Log to file
exec > "$LOG_DIR/backup_$DATE.log" 2>&1

echo "Starting MySQL backup at $(date)"

# Use absolute paths for all commands
/usr/bin/mysqldump --all-databases --single-transaction --quick --lock-tables=false | /bin/gzip > "$BACKUP_FILE"

# Verify backup file was created and has content
if [ ! -f "$BACKUP_FILE" ] || [ ! -s "$BACKUP_FILE" ]; then
    echo "ERROR: Backup file was not created or is empty" >&2
    exit 1
fi

# Verify backup is a valid gzip file
if ! /bin/gzip -t "$BACKUP_FILE" 2>/dev/null; then
    echo "ERROR: Backup file is not a valid gzip file" >&2
    exit 1
fi

echo "Backup completed successfully at $(date)"
echo "Backup file: $BACKUP_FILE"
echo "Backup size: $(/bin/ls -lh "$BACKUP_FILE" | awk '{print $5}')"

# Release lock automatically when script exits
exit 0
