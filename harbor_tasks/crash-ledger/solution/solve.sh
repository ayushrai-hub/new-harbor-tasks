#!/bin/bash
# Oracle solution for crash-consistent ledger system
# Uses Python for robust JSON processing and state management

python3 << 'PYTHON_SCRIPT'
import json
import os
import sys
from pathlib import Path
from collections import defaultdict

OUTPUT_DIR = Path("/app/output")
EVENTS_DIR = Path("/data/events")
WAL_FILE = OUTPUT_DIR / "ledger.log"
BALANCES_FILE = OUTPUT_DIR / "balances.json"
APPLIED_EVENTS_IDX = OUTPUT_DIR / "applied_events.idx"

# Create output directory
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Initialize files if they don't exist
if not APPLIED_EVENTS_IDX.exists():
    APPLIED_EVENTS_IDX.touch()

if not WAL_FILE.exists():
    WAL_FILE.touch()

def load_applied_events():
    """Load set of already applied event IDs."""
    applied = set()
    if APPLIED_EVENTS_IDX.exists() and APPLIED_EVENTS_IDX.stat().st_size > 0:
        with open(APPLIED_EVENTS_IDX, 'r') as f:
            for line in f:
                event_id = line.strip()
                if event_id:
                    applied.add(event_id)
    return applied

def save_applied_events_batch(applied_set):
    """
    Save all applied events to index atomically.
    
    CRITICAL: Must maintain sorted order for deterministic recovery.
    Must read existing file, merge with new events, write complete sorted list.
    Cannot simply append as this would allow duplicates on crash.
    """
    temp_file = APPLIED_EVENTS_IDX.with_suffix('.tmp')
    
    # Read existing applied events from file
    existing = set()
    if APPLIED_EVENTS_IDX.exists() and APPLIED_EVENTS_IDX.stat().st_size > 0:
        with open(APPLIED_EVENTS_IDX, 'r') as f:
            for line in f:
                eid = line.strip()
                if eid:
                    existing.add(eid)
    
    # Merge existing and new events, then sort for deterministic order
    all_events = sorted(existing | applied_set)
    
    # Write all events in sorted order (atomic write)
    with open(temp_file, 'w') as f:
        for eid in all_events:
            f.write(f"{eid}\n")
    
    # Atomic replace
    temp_file.replace(APPLIED_EVENTS_IDX)
    # Force sync for durability
    os.sync()

def save_applied_event(event_id, applied_set):
    """
    Add event ID to applied set and save to index atomically.
    
    CRITICAL: Must maintain sorted order for deterministic recovery.
    """
    if event_id in applied_set:
        return  # Already applied, skip
    
    applied_set.add(event_id)
    # Save all applied events to file (batch write for efficiency)
    save_applied_events_batch(applied_set)

def append_to_wal(event_json):
    """
    Append event to write-ahead log atomically.
    
    CRITICAL: Must write compact JSON (no spaces) and ensure atomicity.
    Requirement 3.6: Must read entire WAL, append, write to temp, then atomic rename.
    """
    temp_wal = WAL_FILE.with_suffix('.tmp')
    # Read existing WAL
    existing_lines = []
    if WAL_FILE.exists() and WAL_FILE.stat().st_size > 0:
        with open(WAL_FILE, 'r', encoding='utf-8') as f:
            existing_lines = f.readlines()
    
    # Ensure event_json is compact (no spaces, proper format)
    # Re-parse and re-serialize to ensure compact format
    try:
        event = json.loads(event_json)
        event_json = json.dumps(event, separators=(',', ':'))
    except (json.JSONDecodeError, TypeError):
        pass  # Already valid JSON, use as-is
    
    # Append new event (compact JSON, one line)
    with open(temp_wal, 'w', encoding='utf-8') as f:
        f.writelines(existing_lines)
        f.write(event_json + '\n')  # Exactly one newline at end
    
    # Atomic replace
    temp_wal.replace(WAL_FILE)
    # Force sync for durability
    os.sync()

def load_balances():
    """Load current balances from JSON file."""
    balances = defaultdict(int)
    if BALANCES_FILE.exists() and BALANCES_FILE.stat().st_size > 0:
        try:
            with open(BALANCES_FILE, 'r') as f:
                data = json.load(f)
                if isinstance(data, dict):
                    balances.update({k: int(v) for k, v in data.items()})
        except (json.JSONDecodeError, ValueError, TypeError):
            # If file is corrupted, start fresh
            pass
    return balances

def save_balances(balances):
    """Save balances to JSON file atomically."""
    temp_file = BALANCES_FILE.with_suffix('.tmp')
    # Sort keys for deterministic output
    sorted_balances = dict(sorted(balances.items()))
    with open(temp_file, 'w') as f:
        json.dump(sorted_balances, f, indent=2)
    temp_file.replace(BALANCES_FILE)
    # Force sync
    os.sync()

def parse_event(line):
    """Parse a single NDJSON event line."""
    line = line.strip()
    if not line:
        return None
    
    try:
        event = json.loads(line)
        if not isinstance(event, dict):
            return None
        
        event_id = event.get('event_id')
        op = event.get('op')
        account = event.get('account')
        amount = event.get('amount')
        
        # Validate required fields
        if not all([event_id, op, account, amount is not None]):
            return None
        
        # Validate types
        if not isinstance(event_id, str) or not isinstance(account, str):
            return None
        if op not in ('credit', 'debit'):
            return None
        if not isinstance(amount, int) or amount <= 0:
            return None
        
        return {
            'event_id': event_id,
            'op': op,
            'account': account,
            'amount': amount
        }
    except (json.JSONDecodeError, ValueError, TypeError):
        return None

def recover_from_wal():
    """Recover state from write-ahead log."""
    applied = load_applied_events()
    balances = load_balances()
    
    if not WAL_FILE.exists() or WAL_FILE.stat().st_size == 0:
        # Save empty balances if file doesn't exist
        if not BALANCES_FILE.exists():
            save_balances(balances)
        return balances, applied
    
    # Track if we applied any new events
    new_events_applied = False
    
    # Process WAL entries in order (Requirement 3.8: skip invalid JSON, continue)
    with open(WAL_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            event = parse_event(line)
            if not event:
                # Invalid JSON or invalid event - skip and continue (Requirement 3.8)
                continue
            
            event_id = event['event_id']
            
            # Skip if already applied (idempotency)
            if event_id in applied:
                continue
            
            # Apply event
            if event['op'] == 'credit':
                balances[event['account']] += event['amount']
            elif event['op'] == 'debit':
                balances[event['account']] -= event['amount']
            
            # Mark as applied (add to set)
            applied.add(event_id)
            new_events_applied = True
    
    # Save all applied events to file if we applied any new ones
    if new_events_applied:
        save_applied_events_batch(applied)
    
    # Save recovered balances
    save_balances(balances)
    return balances, applied

def process_new_events(balances, applied):
    """Process new events from event files."""
    if not EVENTS_DIR.exists() or not EVENTS_DIR.is_dir():
        # Save balances even if no events directory
        save_balances(balances)
        return balances, applied
    
    # Process all files in events directory (handle all file types)
    event_files = []
    if EVENTS_DIR.exists() and EVENTS_DIR.is_dir():
        for item in EVENTS_DIR.iterdir():
            if item.is_file():
                event_files.append(item)
    
    # Process files in lexicographic order (Requirement 1.2: mandatory file order)
    # Within each file, process lines in order (top to bottom)
    events_processed = 0
    for event_file in sorted(event_files):  # Lexicographic order
        try:
            with open(event_file, 'r', encoding='utf-8') as f:
                for line in f:  # Process lines in order (top to bottom)
                    # Don't strip yet - parse_event will handle it
                    event = parse_event(line)
                    if not event:
                        # Invalid event - skip (Requirement 1.5: validation order)
                        continue
                    
                    event_id = event['event_id']
                    
                    # Skip if already applied (idempotency)
                    # Requirement 1.6: If same event_id in multiple files, only first occurrence
                    if event_id in applied:
                        continue  # Already applied from earlier file or line
                    
                    # Write to WAL first (write-ahead logging, Requirement 3.2)
                    # Use compact JSON format (Requirement 3.4)
                    event_json = json.dumps(event, separators=(',', ':'))
                    append_to_wal(event_json)
                    
                    # Apply to balances (Requirement 4.2)
                    if event['op'] == 'credit':
                        balances[event['account']] += event['amount']
                    elif event['op'] == 'debit':
                        balances[event['account']] -= event['amount']
                    
                    # Mark as applied (Requirement 2.3) - add to set first
                    applied.add(event_id)
                    events_processed += 1
        except Exception as e:
            print(f"Error processing file {event_file}: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc()
            continue
    
    # Save all applied events to file once at the end (more efficient)
    if events_processed > 0:
        save_applied_events_batch(applied)
    
    # Save final balances
    save_balances(balances)
    return balances, applied

# Main execution
try:
    # First, recover from any existing WAL
    balances, applied = recover_from_wal()
    
    # Then process new events (pass balances and applied to maintain state)
    balances, applied = process_new_events(balances, applied)
    
    # Ensure balances.json exists even if no events were processed
    if not BALANCES_FILE.exists() or len(balances) == 0:
        # Only save empty dict if truly no events were processed
        if len(balances) == 0:
            save_balances(defaultdict(int))
    
    # Final sync
    os.sync()
    
    sys.exit(0)
except Exception as e:
    print(f"Error: {e}", file=sys.stderr)
    import traceback
    traceback.print_exc()
    sys.exit(1)
PYTHON_SCRIPT
