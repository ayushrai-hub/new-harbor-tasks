FROM python:3.13-slim-bookworm

# Set working directory
WORKDIR /app

# Avoid interactive prompts
ENV DEBIAN_FRONTEND=noninteractive

# Install required system tools
RUN apt-get update && apt-get install -y --no-install-recommends \
    cron \
    gzip \
    coreutils \
    util-linux \
    procps \
    ca-certificates \
    bash \
    build-essential \
    curl \
 && rm -rf /var/lib/apt/lists/*

# Create backup and log directories with proper permissions
RUN mkdir -p /backups/mysql /var/log/mysql-backup /logs/verifier \
 && chmod 755 /backups/mysql /var/log/mysql-backup /logs/verifier

# Create a mock database directory with sample data for backup
RUN mkdir -p /var/lib/mock-mysql \
 && echo "-- MySQL Mock Database Dump" > /var/lib/mock-mysql/sample.sql \
 && echo "-- Server version: 8.0.0-mock" >> /var/lib/mock-mysql/sample.sql \
 && echo "" >> /var/lib/mock-mysql/sample.sql \
 && echo "CREATE DATABASE IF NOT EXISTS testdb;" >> /var/lib/mock-mysql/sample.sql \
 && echo "USE testdb;" >> /var/lib/mock-mysql/sample.sql \
 && echo "" >> /var/lib/mock-mysql/sample.sql \
 && echo "CREATE TABLE users (" >> /var/lib/mock-mysql/sample.sql \
 && echo "  id INT PRIMARY KEY," >> /var/lib/mock-mysql/sample.sql \
 && echo "  name VARCHAR(100)," >> /var/lib/mock-mysql/sample.sql \
 && echo "  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP" >> /var/lib/mock-mysql/sample.sql \
 && echo ");" >> /var/lib/mock-mysql/sample.sql \
 && echo "" >> /var/lib/mock-mysql/sample.sql \
 && echo "INSERT INTO users VALUES (1, 'Alice', '2024-01-01 00:00:00');" >> /var/lib/mock-mysql/sample.sql \
 && echo "INSERT INTO users VALUES (2, 'Bob', '2024-01-02 00:00:00');" >> /var/lib/mock-mysql/sample.sql \
 && echo "" >> /var/lib/mock-mysql/sample.sql \
 && echo "-- Dump completed" >> /var/lib/mock-mysql/sample.sql

# Create mock mysqldump that simulates real mysqldump behavior
# This outputs the sample database content - no MySQL server required
RUN echo '#!/bin/sh' > /usr/bin/mysqldump \
 && echo '# Mock mysqldump for testing cron backup scripts' >> /usr/bin/mysqldump \
 && echo 'if [ -f /var/lib/mock-mysql/sample.sql ]; then' >> /usr/bin/mysqldump \
 && echo '  /bin/cat /var/lib/mock-mysql/sample.sql' >> /usr/bin/mysqldump \
 && echo 'else' >> /usr/bin/mysqldump \
 && echo '  echo "mysqldump: error: Cannot find database file" >&2' >> /usr/bin/mysqldump \
 && echo '  exit 1' >> /usr/bin/mysqldump \
 && echo 'fi' >> /usr/bin/mysqldump \
 && chmod +x /usr/bin/mysqldump

# Ensure cron directories exist
RUN mkdir -p /etc/cron.d /var/spool/cron/crontabs \
 && chmod 1730 /var/spool/cron/crontabs

# Copy intentionally broken backup script
COPY mysql_backup.sh /usr/local/bin/mysql_backup.sh
RUN chmod +x /usr/local/bin/mysql_backup.sh

# Copy intentionally broken cron job definition
COPY mysql-backup-cron /etc/cron.d/mysql-backup
RUN chmod 0644 /etc/cron.d/mysql-backup

# Ensure cron logs go somewhere visible
RUN touch /var/log/cron.log

# Start cron in foreground (required for container)
CMD ["cron", "-f"]
