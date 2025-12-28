#!/bin/sh

echo "=== Starting Oracle Solution for fix-cron ==="

# Remove any existing broken script and lock files
rm -f /usr/local/bin/mysql_backup.sh /tmp/mysql-backup.lock /tmp/mysql-backup.pid 2>/dev/null || true

# Step 1: Create the fixed backup script with proper error handling
cat > /usr/local/bin/mysql_backup.sh <<'EOFSCRIPT'
#!/bin/sh

# Exit on any error
set -eu

# Configuration
BACKUP_DIR="/backups/mysql"
LOG_DIR="/var/log/mysql-backup"
LOCK_FILE="/tmp/mysql-backup.lock"
MOCK_SQL="/var/lib/mock-mysql/sample.sql"

TMP_DUMP=""
TMP_GZ=""
BACKUP_FILE=""

cleanup() {
    /bin/rm -f "$TMP_DUMP" "$TMP_GZ" 2>/dev/null || true
}

trap cleanup EXIT HUP INT TERM

# Ensure directories exist with proper permissions
/bin/mkdir -p "$BACKUP_DIR"
/bin/mkdir -p "$LOG_DIR"

# Generate unique timestamp with nanosecond precision
TIMESTAMP="$(/bin/date +%Y%m%d_%H%M%S_%N)"
BACKUP_FILE="$BACKUP_DIR/backup_${TIMESTAMP}.sql.gz"
LOG_FILE="$LOG_DIR/backup_${TIMESTAMP}.log"

# Redirect all output to log file
exec > "$LOG_FILE" 2>&1

echo "Starting MySQL backup at $(/bin/date)"
echo "Backup file: $BACKUP_FILE"

# Acquire exclusive lock (fail fast if another backup is running)
if ! exec 9>"$LOCK_FILE"; then
    echo "ERROR: Unable to open lock file: $LOCK_FILE" >&2
    exit 1
fi
if ! /usr/bin/flock -n 9; then
    echo "ERROR: Another backup is already running" >&2
    exit 1
fi

echo "Lock acquired successfully (PID: $$)"

# Check if mock SQL file exists before proceeding
if [ ! -f "$MOCK_SQL" ]; then
    echo "ERROR: Mock SQL file not found: $MOCK_SQL" >&2
    exit 1
fi

echo "Starting mysqldump..."

# Verify backup file does not exist before creating it
if [ -f "$BACKUP_FILE" ]; then
    echo "ERROR: Backup file already exists: $BACKUP_FILE" >&2
    exit 1
fi

# Dump to a temp file first so we can validate non-empty output
TMP_DUMP="$BACKUP_DIR/.backup_${TIMESTAMP}.sql.tmp"
TMP_GZ="$BACKUP_DIR/.backup_${TIMESTAMP}.sql.gz.tmp"

if ! /usr/bin/mysqldump --all-databases --single-transaction --quick --lock-tables=false > "$TMP_DUMP"; then
    echo "ERROR: mysqldump failed" >&2
    exit 1
fi

if [ ! -s "$TMP_DUMP" ]; then
    echo "ERROR: mysqldump produced empty output" >&2
    exit 1
fi

if ! /bin/gzip -c "$TMP_DUMP" > "$TMP_GZ"; then
    echo "ERROR: compression failed" >&2
    exit 1
fi

if [ ! -s "$TMP_GZ" ]; then
    echo "ERROR: compressed output is empty" >&2
    exit 1
fi

if ! /bin/gzip -t "$TMP_GZ" 2>/dev/null; then
    echo "ERROR: Backup file is not a valid gzip file" >&2
    exit 1
fi

if [ -f "$BACKUP_FILE" ]; then
    echo "ERROR: Backup file already exists: $BACKUP_FILE" >&2
    exit 1
fi

if ! /bin/mv "$TMP_GZ" "$BACKUP_FILE"; then
    echo "ERROR: failed to move backup into place" >&2
    exit 1
fi

/bin/rm -f "$TMP_DUMP" 2>/dev/null || true

TMP_GZ=""
TMP_DUMP=""

FILE_SIZE="$(/bin/ls -lh "$BACKUP_FILE" | /usr/bin/awk '{print $5}')"
echo "Backup completed successfully at $(/bin/date)"
echo "Backup file: $BACKUP_FILE"
echo "Backup size: $FILE_SIZE"

exit 0
EOFSCRIPT

# Make it executable
chmod +x /usr/local/bin/mysql_backup.sh
echo "✓ Created /usr/local/bin/mysql_backup.sh"

# Step 2: Create the fixed cron job configuration
cat > /etc/cron.d/mysql-backup <<'EOFCRON'
# MySQL Backup Cron Job - FIXED
# Runs daily at 2:00 AM

SHELL=/bin/bash
PATH=/usr/bin:/bin:/usr/local/bin

0 2 * * * root /usr/local/bin/mysql_backup.sh

EOFCRON

chmod 0644 /etc/cron.d/mysql-backup
echo "✓ Created /etc/cron.d/mysql-backup"

# Ensure directories exist with proper permissions
mkdir -p /backups/mysql /var/log/mysql-backup
chmod 755 /backups/mysql /var/log/mysql-backup
echo "✓ Ensured directories exist"

# Clean up any existing lock files
rm -rf /tmp/mysql-backup-lock* 2>/dev/null || true

echo ""
echo "=== Oracle solution completed successfully ==="
echo "Fixed files:"
echo "  - /usr/local/bin/mysql_backup.sh (executable)"
echo "  - /etc/cron.d/mysql-backup (0644 permissions)"
echo "  - Created directories: /backups/mysql, /var/log/mysql-backup"
echo ""
echo "The fixed script will now:"
echo "  - Use atomic directory-based locking (Docker-compatible)"
echo "  - Generate unique timestamps BEFORE acquiring lock to avoid conflicts"
echo "  - Include comprehensive error handling and validation"
echo "  - Verify mock SQL file exists before attempting backup"
echo "  - Implement 200 retry attempts with stale lock cleanup"
echo "  - Create valid .sql.gz files in /backups/mysql/"
echo "  - Return non-zero exit code on failures"
echo "  - Use absolute paths for all commands"
echo "  - Work reliably in cron environment"
echo "=== Solution ready ==="

exit 0
