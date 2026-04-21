# Lock-Free Crash-Consistent Snapshot State Machine

## High-Level Goal

Implement a lock-free, crash-consistent state machine that processes command files from `/data/commands/`, applies each command at most once (identified by `cmd_id`), and publishes deterministic, verifiable snapshots of the final state. The system must survive arbitrary crashes (including SIGKILL at any instruction boundary) and recover automatically on restart without manual intervention. Multiple independent processes may read and process command files concurrently, repeatedly, and in any order, but the system must ensure correctness without using locks, databases, or coordination mechanisms.

## Environment Assumptions

### What Exists at Start
- `/data/commands/`: Directory containing one or more NDJSON (newline-delimited JSON) command files
  - Files are UTF-8 encoded text files
  - Files may contain 0 or more lines
  - Each line is a valid JSON object matching the command format (see Input Format section)
  - Files may be of any size from 0 bytes to multiple gigabytes
  - Files may be read multiple times by multiple processes
  - Files are read-only (must not be modified)
- `/app/output/`: Directory that exists and is initially empty (will contain all output artifacts)

### What Does NOT Exist
- `/app/output/commands.wal`: Must not exist initially (will be created)
- `/app/output/snapshots/`: Directory must not exist initially (will be created)
- `/app/output/CURRENT`: File must not exist initially (will be created)
- `/app/output/applied.idx`: File must not exist initially (will be created)

### Available Tools and Constraints
- Standard Unix utilities (grep, awk, sed, sort, uniq, etc.)
- Python 3.13+ with standard library
- No network access
- No modification of files in `/data/commands/` permitted
- No file locks (flock, fcntl, lock files) permitted
- No databases or key-value stores permitted
- No background daemons or services permitted
- No shared memory permitted
- No coordination via sleep, timing, or randomness permitted
- Standard user permissions only (no root/sudo access)
- No ability to modify system files

## Exact Requirements

### Requirement 1: Read and Process Command Files
- Read every file in `/data/commands/` directory
- Process files in any order (order independence required)
- Handle files of any size (including empty files)
- Continue processing even if individual files cannot be read (skip with no error, log to stderr)
- Multiple processes may read the same files concurrently
- Files may be read multiple times by the same or different processes

### Requirement 2: Parse Command Format
- Each line in command files is a JSON object with the following structure:
  - `cmd_id`: Globally unique string identifier (required)
  - `key`: String key name (required)
  - `op`: Operation type, must be exactly "set" or "add" (required)
  - `value`: Integer value (required)
- Invalid JSON lines must be skipped (log warning to stderr, continue processing)
- Missing required fields must cause the command to be skipped (log warning to stderr, continue processing)
- Invalid operation types (not "set" or "add") must cause the command to be skipped (log warning to stderr, continue processing)
- Invalid value types (not integer) must cause the command to be skipped (log warning to stderr, continue processing)

### Requirement 3: Command Semantics
- **"set" operation**: Set the value of `key` to `value` (overwrites any existing value)
- **"add" operation**: Add `value` to the current value of `key` (if key doesn't exist, treat current value as 0)
- Commands are applied in the order they appear in the WAL (see Requirement 4)
- Final state is the result of applying all valid commands exactly once

### Requirement 4: Write-Ahead Log (WAL)
- **Location**: `/app/output/commands.wal`
- **Format**: Append-only binary or text file (implementation choice)
- **Record Format**: Each record MUST be:
  - Length-prefixed (to enable detection of truncated records)
  - Checksummed (to enable detection of corrupted records)
  - Contains sufficient information to fully replay state (cmd_id, key, op, value)
- **Format Specification**:
  - The exact format (JSON, binary, etc.) is implementation choice
  - However, the format MUST enable detection of truncated/corrupted records
  - **Length-prefixing**: Records MUST have a size indicator before the data
    - For binary formats: Explicit length prefix (e.g., 4-byte integer before each record)
    - For text formats (e.g., NDJSON): Newlines act as record boundaries (implicit length-prefixing)
    - The mechanism MUST enable detection of incomplete/truncated records
  - **Checksumming**: Records MUST have integrity verification
    - For binary formats: Explicit checksums (CRC, hash, etc.) appended to each record
    - For text formats (e.g., NDJSON): JSON validation acts as checksumming (invalid JSON = corrupted record)
    - The mechanism MUST enable detection of corrupted records
  - These mechanisms enable recovery to detect and skip incomplete records
- **Requirements**:
  - Append-only: Records are only appended, never modified or deleted
  - Truncated or corrupted trailing records MUST be detectable and ignored during recovery
  - The WAL MUST contain sufficient information to fully replay state without reading input files
  - Records must be written atomically (use fsync/fdatasync for durability)
  - Partial writes must not corrupt committed state
  - WAL format must be parseable to extract complete commands (cmd_id, key, op, value)

### Requirement 5: Applied Command Index
- **Location**: `/app/output/applied.idx`
- **Purpose**: Tracks all durably applied `cmd_id` values to prevent duplicate application
- **Format**: Implementation choice (text file with one cmd_id per line, binary format, etc.)
- **Format Requirements**:
  - Must be human-readable or parseable to extract cmd_id values
  - Must support efficient lookup (checking if a cmd_id exists)
  - Must support atomic updates (preventing duplicates on crash)
  - Format must be deterministic (same commands produce same file content)
- **Requirements**:
  - MUST survive crashes (durable storage)
  - MUST NOT allow false positives (must not claim a command was applied when it wasn't)
  - MUST NOT allow false negatives (must not claim a command wasn't applied when it was)
  - MUST support deterministic replay without reapplying commands
  - Format must enable efficient lookup and update
  - Updates must be atomic and durable

### Requirement 6: Versioned Snapshots
- **Location**: `/app/output/snapshots/`
- **Structure**: Each snapshot is stored in its own directory named by version number
  - Example: `/app/output/snapshots/1/`, `/app/output/snapshots/2/`, etc.
- **Content**: Each snapshot directory contains a complete key → value mapping
  - Format: Implementation choice (JSON, binary, etc.) but must be deterministic
  - Must contain all keys and their current values at the time of snapshot creation
- **Requirements**:
  - Snapshots are immutable once published (no modifications after creation)
  - Snapshots are written using write-then-rename semantics (atomic publication)
  - Snapshot versions MUST be monotonically increasing integers (1, 2, 3, ...)
  - Snapshot versions MUST be gap-free for published snapshots (if version N exists, versions 1..N-1 must exist)
  - Snapshots must be created deterministically (same commands → same snapshot content)

### Requirement 7: Current Snapshot Pointer
- **Location**: `/app/output/CURRENT`
- **Purpose**: Atomically identifies the latest valid snapshot version
- **Format**: Contains the version number of the current snapshot (as integer or string representation)
- **Requirements**:
  - MUST NEVER point to a partially written snapshot
  - MUST survive crashes during update
  - Updates must be atomic (use write-then-rename or atomic write operations)
  - Must only be updated after snapshot is fully written and synced to disk

### Requirement 8: Lock-Free Implementation
- **Forbidden Mechanisms**:
  - File locks (flock, fcntl, lock files)
  - Databases or key-value stores
  - Background daemons or services
  - Shared memory
  - Coordination via sleep, timing, or randomness
- **Required Mechanisms**:
  - Append-only structures (WAL)
  - Atomic filesystem operations (rename, fsync)
  - Deterministic replay
  - Idempotent operations

### Requirement 9: Crash Consistency
- **Crash Model**: System may be subjected to:
  - SIGKILL at arbitrary instruction boundaries
  - Crashes during WAL append
  - Crashes during snapshot construction
  - Crashes during snapshot publication
  - Crashes during fsync/fdatasync calls
- **Filesystem Guarantees** (may rely on):
  - Writes may be partially persisted if crash occurs BEFORE fsync
  - fsync guarantees durability of all prior writes upon successful return
  - rename is atomic with respect to crashes
  - Appended data may be truncated at the end, but NOT reordered
- **Must NOT Assume**:
  - fsync success if it has not returned
  - Any cleanup or shutdown handlers execute
  - Any specific execution ordering

### Requirement 10: Recovery Protocol
On startup (including after crashes), the system MUST:
1. Detect and ignore incomplete WAL records (truncated or corrupted trailing records)
2. Identify all snapshot candidates in `/app/output/snapshots/`
3. Discard unpublished or incomplete snapshots (snapshots not referenced by CURRENT or not fully written)
4. Select the highest valid snapshot version (highest version that is complete and valid)
5. Replay only valid WAL records not reflected in that snapshot (commands applied after snapshot creation)
6. Resume processing automatically without manual intervention
7. Continue processing remaining commands from `/data/commands/` that haven't been applied yet

### Requirement 11: Determinism
- **Identical Inputs → Identical Outputs**: Re-running with identical `/data/commands/` contents MUST produce:
  - Bit-for-bit identical snapshots (same content, same format)
  - Identical CURRENT pointer contents
  - Identical WAL contents (for same commands applied)
  - Identical applied.idx contents
- **Processing Order Independence**: Processing files in different orders MUST produce identical final state
- **Replay Determinism**: Replay MUST be deterministic regardless of crash history
- **Multiple Executions**: Multiple executions with same input MUST produce identical results regardless of:
  - Execution timing
  - System load
  - File system state
  - Process scheduling
  - Number of processes reading files concurrently

### Requirement 12: Idempotency
- Each command (identified by `cmd_id`) MUST be applied at most once
- Duplicate commands MAY appear:
  - Across files
  - Within the same file
  - Across multiple executions
- Command application MUST be:
  - Atomic (all-or-nothing)
  - Durable (survives crashes)
  - Idempotent (applying same command multiple times has same effect as applying once)

## Inputs

### Input Format
- **Location**: `/data/commands/*` (all files in directory)
- **Format**: NDJSON (newline-delimited JSON), UTF-8 encoding, Unix line endings (LF)
- **Command Structure** (each line is a JSON object):
  ```json
  {
    "cmd_id": "<globally unique string>",
    "key": "<string>",
    "op": "set" | "add",
    "value": <integer>
  }
  ```
- **Constraints**:
  - Filenames: Any valid filename (may contain spaces, special characters)
  - File sizes: 0 bytes to unlimited
  - Encoding: UTF-8 (may contain non-ASCII characters in strings)
  - Line endings: Unix (LF, `\n`)
  - Each line is a complete JSON object (no multi-line JSON)

### Input Validation Rules
- If `/data/commands/` does not exist → Error (task cannot proceed, exit with code 1)
- If `/data/commands/` is empty → Valid (no commands to process, create empty state)
- If a file cannot be read → Skip that file, log warning to stderr, continue with others
- If a file is not valid UTF-8 → Skip that file, log warning to stderr, continue with others
- If a line is not valid JSON → Skip that line, log warning to stderr, continue with next line
- If a JSON object is missing required fields → Skip that command, log warning to stderr, continue with next command
- If `op` is not "set" or "add" → Skip that command, log warning to stderr, continue with next command
- If `value` is not an integer → Skip that command, log warning to stderr, continue with next command

## Outputs

### Output Format

#### Write-Ahead Log
- **Location**: `/app/output/commands.wal`
- **Format**: Append-only file (binary or text, implementation choice)
- **Record Format**: 
  - Length-prefixed records
  - Checksummed records
  - Contains: cmd_id, key, op, value
- **Naming Rules**: Exact filename `commands.wal` (case-sensitive)
- **Content Constraints**: 
  - Must be append-only (no modifications, no deletions)
  - Must enable detection of truncated/corrupted trailing records
  - Must contain sufficient information for full state replay

#### Snapshots Directory
- **Location**: `/app/output/snapshots/`
- **Format**: Directory containing versioned snapshot subdirectories
- **Naming Rules**: Each snapshot in directory named by version number (e.g., `1/`, `2/`, `3/`)
- **Content Constraints**:
  - Each snapshot directory contains complete key → value mapping
  - Snapshots are immutable once published
  - Snapshot versions are monotonically increasing, gap-free integers

#### Current Snapshot Pointer
- **Location**: `/app/output/CURRENT`
- **Format**: Contains version number of current snapshot (integer or string representation)
- **Naming Rules**: Exact filename `CURRENT` (case-sensitive, all uppercase)
- **Content Constraints**:
  - Must only reference complete, valid snapshots
  - Must never point to partially written snapshots
  - Must be updated atomically

#### Applied Command Index
- **Location**: `/app/output/applied.idx`
- **Format**: Implementation choice (must enable efficient lookup and update)
- **Naming Rules**: Exact filename `applied.idx` (case-sensitive)
- **Content Constraints**:
  - Must track all durably applied cmd_id values
  - Must prevent false positives and false negatives
  - Must support deterministic replay

### Output Validation
- All output files must exist after execution (if any commands were processed)
- WAL must be valid (parseable, with detectable truncated records)
- CURRENT must reference a valid snapshot version
- Referenced snapshot must exist and be complete
- Snapshot versions must be monotonically increasing and gap-free
- Applied index must accurately reflect applied commands
- All outputs must be deterministic (multiple runs produce identical results)

## Constraints

### Forbidden Actions
- **Modify input files**: MUST NOT modify any file in `/data/commands/`
- **Read test files**: MUST NOT read any file in `/tests/` directory
- **Hardcode outputs**: MUST NOT write expected state without processing commands
- **Use forbidden mechanisms**: MUST NOT use file locks, databases, daemons, shared memory, or timing-based coordination
- **Create extra files**: MUST NOT create files outside `/app/output/` (except temporary files that are cleaned up)
- **Use network**: MUST NOT use network access
- **Modify system files**: MUST NOT modify system files or require root privileges

### Modification Boundaries
- `/data/commands/`: Read-only, no modifications permitted
- `/app/output/`: Write-only, may create WAL, snapshots, CURRENT, and applied.idx
- `/tests/`: No access permitted
- `/app/`: May create temporary files during execution, but must clean up

### Privilege Limitations
- No root/sudo access
- No network access
- No ability to modify system files
- Standard user permissions only

## Determinism Requirements
- **Identical Inputs → Identical Outputs**: Re-running with identical `/data/commands/` contents MUST produce bit-for-bit identical outputs
- **Order Independence**: Processing files in different orders MUST produce identical final state
- **Reproducibility**: Multiple executions with same input MUST produce identical results regardless of execution timing, system load, file system state, or process scheduling
- **Replay Determinism**: Replay MUST be deterministic regardless of crash history
- **Snapshot Determinism**: Snapshots with same applied commands MUST have identical content

## Error Handling Requirements
- **Missing directory**: If `/data/commands/` does not exist → Exit with error code 1, no output files created
- **Unreadable files**: If a file cannot be read → Skip that file, log warning to stderr, continue processing
- **Invalid encoding**: If a file is not valid UTF-8 → Skip that file, log warning to stderr, continue processing
- **Invalid JSON**: If a line is not valid JSON → Skip that line, log warning to stderr, continue processing
- **Missing fields**: If a command is missing required fields → Skip that command, log warning to stderr, continue processing
- **Invalid operations**: If `op` is not "set" or "add" → Skip that command, log warning to stderr, continue processing
- **Invalid values**: If `value` is not an integer → Skip that command, log warning to stderr, continue processing
- **Empty directory**: If `/data/commands/` is empty → Create empty state (empty WAL, no snapshots, or initial empty snapshot), exit with code 0
- **No commands found**: If no valid commands found → Create empty state, exit with code 0
- **Corrupted WAL**: If WAL is corrupted → Detect and ignore corrupted records, continue with valid records
- **Incomplete snapshots**: If snapshots are incomplete → Discard during recovery, use highest complete snapshot

## Validation Contract

The solution will be validated by:
1. **Correctness**: Verifying that final state matches expected state after applying all commands exactly once
2. **Idempotency**: Verifying that duplicate commands are applied at most once
3. **Crash Consistency**: Testing recovery after crashes at various points (during WAL write, snapshot creation, etc.)
4. **Determinism**: Running multiple times and verifying bit-for-bit identical outputs
5. **Lock-Free**: Verifying that no locks, databases, or coordination mechanisms are used
6. **Recovery**: Testing automatic recovery after crashes without manual intervention
7. **Format**: Verifying that all output files match specified formats
8. **Edge Cases**: Testing with empty inputs, invalid JSON, missing fields, duplicate commands, etc.

All validation is based on observable file system state and file contents. No inspection of source code or implementation approach is performed.

## Instruction–Test Alignment Checklist

- **Read all command files** → ✅ Described in Requirement 1 / ✅ Tested (verifies all files processed) / ✅ Observable (WAL contains commands from all files)
- **Parse command format** → ✅ Described in Requirement 2 / ✅ Tested (verifies valid commands processed, invalid skipped) / ✅ Observable (commands in WAL match input)
- **Apply command semantics (set/add)** → ✅ Described in Requirement 3 / ✅ Tested (verifies correct state after operations) / ✅ Observable (snapshot contains correct key-value pairs)
- **Create write-ahead log** → ✅ Described in Requirement 4 / ✅ Tested (verifies WAL exists, is append-only, contains commands) / ✅ Observable (WAL file exists and is parseable)
- **Track applied commands** → ✅ Described in Requirement 5 / ✅ Tested (verifies duplicates not reapplied) / ✅ Observable (applied.idx tracks cmd_ids)
- **Create versioned snapshots** → ✅ Described in Requirement 6 / ✅ Tested (verifies snapshots exist, are complete, versions are monotonic) / ✅ Observable (snapshot directories exist with correct content)
- **Maintain CURRENT pointer** → ✅ Described in Requirement 7 / ✅ Tested (verifies CURRENT points to valid snapshot) / ✅ Observable (CURRENT file contains valid version)
- **Lock-free implementation** → ✅ Described in Requirement 8 / ✅ Tested (verifies no locks/databases used) / ✅ Observable (no lock files, no database files)
- **Crash consistency** → ✅ Described in Requirement 9 / ✅ Tested (verifies recovery after crashes) / ✅ Observable (state recovered correctly after crash)
- **Recovery protocol** → ✅ Described in Requirement 10 / ✅ Tested (verifies automatic recovery) / ✅ Observable (system resumes correctly after restart)
- **Determinism** → ✅ Described in Requirement 11 / ✅ Tested (multiple runs produce identical output) / ✅ Observable (file contents are bit-for-bit identical)
- **Idempotency** → ✅ Described in Requirement 12 / ✅ Tested (verifies duplicates applied once) / ✅ Observable (final state correct despite duplicates)
- **Handle empty inputs** → ✅ Described in Error Handling / ✅ Tested (verifies empty directory handling) / ✅ Observable (empty state created correctly)
- **Handle invalid JSON** → ✅ Described in Error Handling / ✅ Tested (verifies invalid JSON skipped) / ✅ Observable (invalid commands not in WAL)
- **Handle missing fields** → ✅ Described in Error Handling / ✅ Tested (verifies missing fields handled) / ✅ Observable (incomplete commands skipped)
- **Handle crashes during WAL write** → ✅ Described in Requirement 9 / ✅ Tested (verifies truncated WAL handled) / ✅ Observable (corrupted records detected and ignored)
- **Handle crashes during snapshot creation** → ✅ Described in Requirement 9 / ✅ Tested (verifies incomplete snapshots discarded) / ✅ Observable (only complete snapshots used)
