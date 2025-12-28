#!/bin/sh

# Broken MySQL backup script - DO NOT USE IN PRODUCTION
# This script has multiple realistic bugs that cause it to fail under cron

# Missing: set -e for proper error handling
# Missing: set -o pipefail

# Set basic paths - using relative paths that might not work in cron
BACKUP_DIR="/backups/mysql"
LOG_DIR="/var/log/mysql-backup"
LOCK_FILE="/tmp/mysql-backup.lock"
DATE=$(date +%s)
BACKUP_FILE="$BACKUP_DIR/backup_$DATE.sql.gz"

# Create directories - but no error checking
mkdir -p "$BACKUP_DIR"
mkdir -p "$LOG_DIR"

# Broken locking - simple file check that can fail with race conditions
if [ -f "$LOCK_FILE" ]; then
    echo "Another backup is running" >&2
    exit 1
fi
echo $$ > "$LOCK_FILE"

# Broken: output goes to stdout first, then redirects - loses initial output
echo "Starting MySQL backup at $(date)"

# Broken logging - redirects after some output already sent
exec > "$LOG_DIR/backup_$DATE.log" 2>&1

# Broken: using relative commands that won't work in cron's minimal PATH
# Broken: no error handling on mysqldump failure
mysqldump --all-databases --single-transaction --quick --lock-tables=false | gzip > "$BACKUP_FILE"

# Broken: no validation of backup file creation
# Broken: no check for empty output
# Broken: no gzip integrity check
# Broken: script appears to succeed even if mysqldump fails

echo "Backup completed at $(date)"
echo "Backup file: $BACKUP_FILE"

# Broken: no cleanup of lock file on failure
rm -f "$LOCK_FILE"

# Broken: always exits 0 even on failure
exit 0
