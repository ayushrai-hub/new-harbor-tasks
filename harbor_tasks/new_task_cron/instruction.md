# Diagnose and Fix a Broken Cron-Driven MySQL Backup Script

## Overview

You are given a Linux system with a cron-scheduled shell script intended to create daily MySQL database backups.  
Although the setup appears correct at first glance, **the cron job does not reliably produce valid backups**.

The system is **intentionally misconfigured** with multiple realistic bugs.  
Your task is to **diagnose and fix the existing setup** so that the backup process works correctly **when executed by cron**, not just when run manually.

This task evaluates real-world debugging skills related to cron execution, shell scripting, environment handling, and operational reliability.

## System Description

The system contains:

- A shell script at `/usr/local/bin/mysql_backup.sh` intended to perform a MySQL backup
- A cron job configuration at `/etc/cron.d/mysql-backup`
- A backup destination directory at `/backups/mysql/`
- A log directory at `/var/log/mysql-backup/`
- A mock `mysqldump` command that simulates database backup output

Despite this setup:

- The backup script fails when run under cron (but may appear to work manually)
- Errors are silently swallowed or misreported
- Multiple common real-world mistakes are present

## Your Objective

You must modify the system so that **all** of the following conditions are met:

1. The backup script executes successfully when triggered by cron
2. Valid, compressed backup files are created in `/backups/mysql/`
3. The backup process is safe to run repeatedly without overwriting previous backups
4. Failures are clearly logged and return a non-zero exit code
5. Concurrent executions are prevented using file locking

## Backup File Requirements

- Backup files **must** be written to: `/backups/mysql/`
- Each backup file must:
  - Have a `.sql.gz` extension
  - Be a valid gzip-compressed file with integrity validation
  - Include a high-precision timestamp (nanoseconds; 9+ digits) in the filename for uniqueness
- Existing backup files must **not** be deleted or overwritten
- **Defensive validation requirements**:
  - The script must validate that mysqldump output is non-empty and fail if empty
  - Gzip integrity must be verified after compression, with corrupted files cleaned up
  - No partial or corrupted backup files should remain on disk in failure scenarios
  - File operation failures (permission denied, disk space, etc.) must be handled with proper cleanup

## Script Reliability Requirements

You must fix issues related to one or more of the following areas:

- **PATH handling**: Commands must work under cron's minimal environment
- **Absolute paths**: All command invocations must use absolute paths
- **Error handling**: Script must fail immediately on errors (use `set -e` or equivalent)
- **Quoting**: Variables should be properly quoted
- **Locking**: Concurrent executions must be prevented using `flock` or similar
  - The lock must be stored at `/tmp/mysql-backup.lock`
- **Logging**: All output must be logged to a file in `/var/log/mysql-backup/`
- **Exit codes**: Failures must result in non-zero exit codes

## Cron Configuration Requirements

The cron job must:

- Use the absolute path to the backup script
- Not rely on shell profiles (`.bashrc`, `.profile`, etc.)
- Have proper file permissions (0644)
- Include a trailing newline (required by cron)

## Constraints

You must **not**:

- Install a MySQL server (a mock mysqldump is provided)
- Use systemd timers or other schedulers instead of cron
- Use Python or any other scripting language
- Require network access
- Change the cron schedule timing

This task must be solved using **shell scripting and cron configuration only**.

## Verification

Your solution will be validated by:

1. Running the backup script in a cron-like environment
2. Verifying backup files are valid gzip archives with SQL content
3. Testing that multiple runs create unique backup files
4. Simulating concurrent executions to verify locking
5. Testing failure scenarios return non-zero exit codes with no partial backups left behind
6. Verifying log files are created with meaningful messages
7. Checking that the cron job uses absolute paths
8. Validating that mysqldump empty output is rejected as failure
9. Confirming gzip integrity validation and cleanup of corrupted files
10. Ensuring file operation failures (permission denied, disk space, etc.) are handled properly

## Deliverable

Ensure that:

- The backup script at `/usr/local/bin/mysql_backup.sh` is fixed
- The cron job at `/etc/cron.d/mysql-backup` is fixed
- Both files work together to produce reliable backups under cron execution
