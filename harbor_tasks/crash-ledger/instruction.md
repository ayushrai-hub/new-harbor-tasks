# Crash-Consistent Ledger System

Build a ledger that processes financial events from files in `/data/events/` and writes account balances to `/app/output/balances.json`. It needs to handle crashes, duplicates, and recover automatically.

You'll be processing 200+ events across 50+ accounts from 20+ files. Account names can have special characters (underscores, dashes, dots, Unicode), and balances can go negative.

## What's Available

- `/data/events/` - directory with NDJSON files (one JSON object per line)
- `/app/output/` - empty directory where you'll write output files
- Python 3.13+ with standard library
- Standard Unix tools

No databases, file locks, network access, or external services. Just files and Python.

## The Files You Need to Create

1. `/app/output/ledger.log` - append-only log of all processed events (NDJSON format)
2. `/app/output/balances.json` - final account balances as JSON
3. `/app/output/applied_events.idx` - list of event IDs that have been applied (one per line, sorted)

## Processing Events

Read all files from `/data/events/` in alphabetical order by filename. Within each file, process lines top to bottom.

Each line should be a JSON object like:
```json
{"event_id": "evt-001", "op": "credit", "account": "alice", "amount": 100}
```

Fields:
- `event_id`: non-empty string (can be long, Unicode OK)
- `op`: exactly "credit" or "debit" (case-sensitive)
- `account`: non-empty string (case-sensitive, special chars OK)
- `amount`: positive integer > 0 (up to 2147483647)

Validation order:
1. Skip empty/whitespace-only lines
2. Try parsing JSON - skip if invalid
3. Check all 4 fields exist - skip if missing
4. Check field types (strings vs integers) - skip if wrong
5. Check `op` is "credit" or "debit" - skip if not
6. Check `amount` > 0 - skip if not
7. Check `event_id` and `account` are non-empty - skip if empty

If validation fails at any step, skip the entire line and move on.

## Duplicates

If the same `event_id` appears multiple times (same file or different files), only process the first occurrence. The "first" is determined by: file order (alphabetical), then line order within file. Skip all duplicates entirely - don't write to WAL, don't apply to balances, don't mark as applied.

## Idempotency

Each `event_id` can only be applied once, ever. Before processing any event, check if its `event_id` is already in `/app/output/applied_events.idx`. If it is, skip it completely.

## Write-Ahead Log (WAL)

Before applying any event to balances, write it to `/app/output/ledger.log`. The WAL is append-only - you never modify existing entries.

Format: one JSON object per line, compact format (no spaces). Example:
```
{"event_id":"evt-001","op":"credit","account":"alice","amount":100}
```

Important: write atomically. Read the entire WAL, append the new entry, write to a temp file, then rename. Don't just append directly - that's not crash-safe. After renaming, call `os.sync()` or `os.fsync()` to ensure it's on disk.

If the WAL has corrupted/invalid JSON anywhere, skip those lines and keep processing valid ones.

## Balance Calculation

Track balances in memory as you process events:
- `credit`: add amount to account balance
- `debit`: subtract amount from account balance

Accounts start at 0 when first seen. Balances can go negative. Use integer arithmetic only (no floats).

Account names are case-sensitive: "Alice", "alice", and "ALICE" are three different accounts. Preserve account names exactly as they appear in the input.

## Output Files

### balances.json

JSON object with account names as keys and integer balances as values. Keys must be sorted alphabetically (case-sensitive). Example:
```json
{"Alice":100,"alice":-50,"bob":0}
```

Write atomically: write to `balances.json.tmp`, then rename. Sync after writing. If no accounts exist, write `{}`.

Accounts with zero balance must still appear if they had any events applied.

### applied_events.idx

Plain text file, one `event_id` per line, sorted alphabetically (case-sensitive). No duplicates. No leading/trailing whitespace except the newline.

Update atomically: read entire file, add new event IDs, sort, write to temp file, rename, sync. Don't just append - that can create duplicates on crash.

## Crash Recovery

On startup:
1. Load all event IDs from `applied_events.idx` into memory
2. Load current balances from `balances.json` if it exists and is valid
3. Replay all valid entries from `ledger.log`:
   - Read WAL line by line
   - Parse each line as JSON
   - If event_id is in applied_events.idx, apply it to rebuild balances
   - Skip invalid JSON or entries not in applied_events.idx
4. Process all files from `/data/events/`, skipping events already in applied_events.idx

Process WAL entries in the exact order they appear in the file (line 1, then line 2, etc.). This order takes precedence over input file order.

## Atomicity and Durability

All file writes must be atomic:
- Write to temp file (`.tmp` extension)
- Rename temp file to final name
- Call `sync()` or `fsync()` after rename

This ensures no partial/corrupted files exist, even if the process crashes mid-write.

## Determinism

Same input must produce identical output. Account keys in `balances.json` must be sorted. Event IDs in `applied_events.idx` must be sorted. Multiple runs with same input should produce bit-for-bit identical `balances.json`.

## Error Handling

- Missing `/data/events/` directory: exit with code 1, create no output files
- Empty directory: create empty output files (`{}` for balances.json), exit 0
- Invalid JSON in input: skip line, continue
- Missing fields: skip line, continue
- Corrupted WAL: skip invalid lines, continue with valid ones
- Corrupted balances.json: start with empty balances, recover from WAL
- Corrupted applied_events.idx: start with empty set, recover from WAL

## Constraints

- Don't modify files in `/data/events/`
- Don't read files in `/tests/`
- Don't hardcode event IDs, account names, or balances
- Don't use `echo` or `cat` to write final answers without computation
- Process all events in a single pass (no multiple reads of files)

## State Consistency

At all times, this should be true:
- Every event_id in `applied_events.idx` has a corresponding entry in `ledger.log`
- Every event_id in `applied_events.idx` has been applied to balances
- Balances in `balances.json` match the sum of all applied events (credits minus debits) for each account

This must hold after each event, after recovery, and even if the process crashes.
