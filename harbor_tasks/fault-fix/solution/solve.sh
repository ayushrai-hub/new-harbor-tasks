#!/bin/bash
# Oracle solution for lock-free crash-consistent snapshot state machine
# Uses Python for robust JSON processing and state management

python3 << 'PYTHON_SCRIPT'
import json
import os
import sys
from pathlib import Path
from collections import defaultdict

OUTPUT_DIR = Path("/app/output")
COMMANDS_DIR = Path("/data/commands")
WAL_FILE = OUTPUT_DIR / "commands.wal"
SNAPSHOTS_DIR = OUTPUT_DIR / "snapshots"
CURRENT_FILE = OUTPUT_DIR / "CURRENT"
APPLIED_IDX = OUTPUT_DIR / "applied.idx"

# Create output directory
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Initialize files if they don't exist
if not APPLIED_IDX.exists():
    APPLIED_IDX.touch()

if not WAL_FILE.exists():
    WAL_FILE.touch()

if not SNAPSHOTS_DIR.exists():
    SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)

def load_applied_commands():
    """Load set of already applied command IDs."""
    applied = set()
    if APPLIED_IDX.exists() and APPLIED_IDX.stat().st_size > 0:
        with open(APPLIED_IDX, 'r', encoding='utf-8') as f:
            for line in f:
                cmd_id = line.strip()
                if cmd_id:
                    applied.add(cmd_id)
    return applied

def save_applied_command(cmd_id, applied_set):
    """
    Append command ID to applied index atomically.
    
    CRITICAL: Must maintain sorted order for deterministic recovery.
    Must read existing file, merge with new commands, write complete sorted list.
    Cannot simply append as this would allow duplicates on crash.
    """
    if cmd_id in applied_set:
        return  # Already applied, skip
    
    applied_set.add(cmd_id)
    temp_file = APPLIED_IDX.with_suffix('.tmp')
    
    # Read existing applied commands
    existing = set()
    if APPLIED_IDX.exists() and APPLIED_IDX.stat().st_size > 0:
        with open(APPLIED_IDX, 'r', encoding='utf-8') as f:
            for line in f:
                cid = line.strip()
                if cid:
                    existing.add(cid)
    
    # Merge existing and new commands, then sort for deterministic order
    all_commands = sorted(existing | applied_set)
    
    # Write all commands in sorted order (atomic write)
    with open(temp_file, 'w', encoding='utf-8') as f:
        for cid in all_commands:
            f.write(f"{cid}\n")
    
    # Atomic replace
    temp_file.replace(APPLIED_IDX)
    # Force sync for durability
    os.sync()

def append_to_wal(cmd_json):
    """
    Append command to write-ahead log atomically.
    
    CRITICAL: Must write compact JSON (no spaces) and ensure atomicity.
    Must read entire WAL, append, write to temp, then atomic rename.
    """
    temp_wal = WAL_FILE.with_suffix('.tmp')
    # Read existing WAL
    existing_lines = []
    if WAL_FILE.exists() and WAL_FILE.stat().st_size > 0:
        try:
            with open(WAL_FILE, 'r', encoding='utf-8') as f:
                existing_lines = f.readlines()
        except (UnicodeDecodeError, IOError):
            # Corrupted WAL - start fresh
            existing_lines = []
    
    # Ensure cmd_json is compact (no spaces, proper format)
    # Re-parse and re-serialize to ensure compact format
    try:
        cmd = json.loads(cmd_json)
        cmd_json = json.dumps(cmd, separators=(',', ':'))
    except (json.JSONDecodeError, TypeError):
        pass  # Already valid JSON, use as-is
    
    # Append new command (compact JSON, one line)
    with open(temp_wal, 'w', encoding='utf-8') as f:
        f.writelines(existing_lines)
        f.write(cmd_json + '\n')  # Exactly one newline at end
    
    # Atomic replace
    temp_wal.replace(WAL_FILE)
    # Force sync for durability
    os.sync()

def load_current_snapshot_version():
    """Load current snapshot version from CURRENT file."""
    if not CURRENT_FILE.exists():
        return None
    
    try:
        content = CURRENT_FILE.read_text(encoding='utf-8').strip()
        if not content:
            return None
        return int(content)
    except (ValueError, UnicodeDecodeError):
        return None

def save_current_snapshot_version(version):
    """Save current snapshot version atomically."""
    temp_file = CURRENT_FILE.with_suffix('.tmp')
    with open(temp_file, 'w', encoding='utf-8') as f:
        f.write(str(version) + '\n')
    temp_file.replace(CURRENT_FILE)
    os.sync()

def load_snapshot(version):
    """Load snapshot state from given version."""
    snapshot_dir = SNAPSHOTS_DIR / str(version)
    if not snapshot_dir.exists():
        return None
    
    # Look for state file (try common names)
    state_file = None
    for name in ["state.json", "snapshot.json", "data.json"]:
        candidate = snapshot_dir / name
        if candidate.exists() and candidate.is_file():
            state_file = candidate
            break
    
    # If no standard name, look for any JSON file
    if state_file is None:
        json_files = list(snapshot_dir.glob("*.json"))
        if json_files:
            state_file = json_files[0]
    
    if state_file is None:
        return None
    
    try:
        content = state_file.read_text(encoding='utf-8')
        state = json.loads(content)
        if isinstance(state, dict):
            return {k: int(v) for k, v in state.items() if isinstance(v, (int, str)) and str(v).lstrip('-').isdigit()}
    except (json.JSONDecodeError, UnicodeDecodeError, ValueError):
        pass
    
    return None

def save_snapshot(version, state):
    """Save snapshot state atomically."""
    snapshot_dir = SNAPSHOTS_DIR / str(version)
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    
    # Use state.json as the snapshot file
    state_file = snapshot_dir / "state.json"
    temp_file = state_file.with_suffix('.tmp')
    
    # Sort keys for deterministic output
    sorted_state = dict(sorted(state.items()))
    
    with open(temp_file, 'w', encoding='utf-8') as f:
        json.dump(sorted_state, f, separators=(',', ':'))
    
    # Atomic replace
    temp_file.replace(state_file)
    os.sync()
    
    # Update CURRENT pointer atomically
    save_current_snapshot_version(version)

def get_next_snapshot_version():
    """Get next snapshot version number (monotonically increasing, gap-free)."""
    if not SNAPSHOTS_DIR.exists():
        return 1
    
    versions = []
    for snapshot_dir in SNAPSHOTS_DIR.iterdir():
        if snapshot_dir.is_dir():
            try:
                version = int(snapshot_dir.name)
                versions.append(version)
            except ValueError:
                continue
    
    if len(versions) == 0:
        return 1
    
    return max(versions) + 1

def parse_command(line):
    """Parse a single NDJSON command line."""
    line = line.strip()
    if not line:
        return None
    
    try:
        cmd = json.loads(line)
        if not isinstance(cmd, dict):
            return None
        
        cmd_id = cmd.get('cmd_id')
        key = cmd.get('key')
        op = cmd.get('op')
        value = cmd.get('value')
        
        # Validate required fields
        if not all([cmd_id, key, op, value is not None]):
            return None
        
        # Validate types
        if not isinstance(cmd_id, str) or not isinstance(key, str):
            return None
        if op not in ('set', 'add'):
            return None
        if not isinstance(value, int):
            return None
        
        return {
            'cmd_id': cmd_id,
            'key': key,
            'op': op,
            'value': value
        }
    except (json.JSONDecodeError, ValueError, TypeError):
        return None

def recover_from_wal():
    """Recover state from write-ahead log and existing snapshots."""
    applied = load_applied_commands()
    
    # Try to load current snapshot
    current_version = load_current_snapshot_version()
    state = {}
    
    if current_version is not None:
        snapshot_state = load_snapshot(current_version)
        if snapshot_state is not None:
            state = snapshot_state.copy()
    
    # Process WAL entries in order (skip invalid JSON, continue)
    if WAL_FILE.exists() and WAL_FILE.stat().st_size > 0:
        try:
            with open(WAL_FILE, 'r', encoding='utf-8') as f:
                for line in f:
                    cmd = parse_command(line)
                    if not cmd:
                        # Invalid JSON or invalid command - skip and continue
                        continue
                    
                    cmd_id = cmd['cmd_id']
                    
                    # Skip if already applied (idempotency)
                    if cmd_id in applied:
                        continue
                    
                    # Apply command
                    key = cmd['key']
                    op = cmd['op']
                    value = cmd['value']
                    
                    if op == 'set':
                        state[key] = value
                    elif op == 'add':
                        state[key] = state.get(key, 0) + value
                    
                    # Mark as applied
                    save_applied_command(cmd_id, applied)
        except (UnicodeDecodeError, IOError):
            # Corrupted WAL - start fresh
            pass
    
    return state, applied

def process_new_commands(state, applied):
    """Process new commands from command files."""
    if not COMMANDS_DIR.exists() or not COMMANDS_DIR.is_dir():
        return state, applied
    
    # Process all files in commands directory
    command_files = []
    for item in COMMANDS_DIR.iterdir():
        if item.is_file():
            command_files.append(item)
    
    # Process files in lexicographic order
    commands_processed = 0
    for cmd_file in sorted(command_files):
        try:
            with open(cmd_file, 'r', encoding='utf-8') as f:
                for line in f:
                    cmd = parse_command(line)
                    if not cmd:
                        # Invalid command - skip
                        print(f"Warning: Skipping invalid command in {cmd_file}", file=sys.stderr)
                        continue
                    
                    cmd_id = cmd['cmd_id']
                    
                    # Skip if already applied (idempotency)
                    if cmd_id in applied:
                        continue
                    
                    # Write to WAL first (write-ahead logging)
                    cmd_json = json.dumps(cmd, separators=(',', ':'))
                    append_to_wal(cmd_json)
                    
                    # Apply to state
                    key = cmd['key']
                    op = cmd['op']
                    value = cmd['value']
                    
                    if op == 'set':
                        state[key] = value
                    elif op == 'add':
                        state[key] = state.get(key, 0) + value
                    
                    # Mark as applied
                    save_applied_command(cmd_id, applied)
                    commands_processed += 1
        except (UnicodeDecodeError, IOError) as e:
            print(f"Warning: Error processing file {cmd_file}: {e}", file=sys.stderr)
            continue
    
    return state, applied

# Main execution
try:
    # First, recover from any existing WAL and snapshots
    state, applied = recover_from_wal()
    
    # Then process new commands
    state, applied = process_new_commands(state, applied)
    
    # Create snapshot if we have state or if no snapshots exist
    if len(state) > 0 or get_next_snapshot_version() == 1:
        next_version = get_next_snapshot_version()
        save_snapshot(next_version, state)
    elif load_current_snapshot_version() is None:
        # No state and no snapshots - create empty snapshot
        save_snapshot(1, {})
    
    # Final sync
    os.sync()
    
    sys.exit(0)
except Exception as e:
    print(f"Error: {e}", file=sys.stderr)
    import traceback
    traceback.print_exc()
    sys.exit(1)
PYTHON_SCRIPT
