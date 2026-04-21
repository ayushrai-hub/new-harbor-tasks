#!/bin/bash
# Extreme Global Temporal Ledger Oracle
set +m
set -e

LOG_DIR="/logs/agent"
LOG_FILE="$LOG_DIR/oracle_solution.log"
mkdir -p "$LOG_DIR" 2>/dev/null || true
exec > >(tee -a "$LOG_FILE") 2>&1

echo "=== Extreme Temporal Ledger Oracle ==="
echo "Started at: $(date)"

INPUT_FILE="/app/ledger.log"
OUTPUT_FILE="/app/output.txt"

echo "DEBUG: Listing /app..."
ls -la /app || echo "/app not found"
echo "DEBUG: Listing /..."
ls -la / || echo "/ not found"

if [ ! -f "$INPUT_FILE" ]; then
    echo "ERROR: Input file $INPUT_FILE not found!" >&2
    exit 1
fi

echo "Input records: $(wc -l < "$INPUT_FILE")"

echo "Running reconstruction logic..."

python3 << 'PYTHON_SCRIPT'
import sys
import math
import re
from collections import defaultdict
from pathlib import Path

INPUT_FILE = Path("/app/ledger.log")
OUTPUT_FILE = Path("/app/output.txt")
MAX_STATE = 1_000_000

def main():
    try:
        # Read input file, handle empty file
        if not INPUT_FILE.exists() or INPUT_FILE.stat().st_size == 0:
            OUTPUT_FILE.write_text("")
            return
        raw_lines = INPUT_FILE.read_text().splitlines()
        
        # R1 - Normalize
        VALID_OPS = {"OPEN", "ADD", "SUB", "MUL", "SET", "CLOSE", "XFER", "SYNC", "ASSERT"}
        normalized = []
        for line in raw_lines:
            orig = line
            # Strip leading and trailing whitespace from entire line
            orig_stripped = line.strip()
            if not orig_stripped: continue
            
            # Collapse sequences of two or more consecutive pipes to single pipe
            # Handle ||, |||, ||||, etc.
            # Also handle spaces immediately before or after pipes (they become part of the collapse)
            # Remove spaces that are only whitespace between pipes
            temp_line = orig_stripped
            # Replace " |" or "| " patterns (spaces adjacent to pipes) with just "|"
            temp_line = re.sub(r'\s+\|', '|', temp_line)
            temp_line = re.sub(r'\|\s+', '|', temp_line)
            # Now collapse consecutive pipes
            normalized_line = re.sub(r'\|+', '|', temp_line)
            
            # Split by pipe - keep all fields including empty ones
            parts_raw = normalized_line.split("|")
            
            # Strip whitespace from each individual field
            parts = [p.strip() for p in parts_raw]
            
            # Remove leading empty fields ONLY if they're from leading pipes
            # (don't remove empty fields that are actual data fields)
            # Check: if first field is empty and line started with pipe, remove it
            if parts and not parts[0] and orig_stripped.startswith("|"):
                parts.pop(0)
            # Remove trailing empty fields ONLY if they're from trailing pipes  
            if parts and not parts[-1] and orig_stripped.endswith("|"):
                parts.pop()
            
            # Need at least 4 fields: time, record_id, entity, operation
            # Empty fields after stripping still count as fields for this check
            is_malformed = len(parts) < 4
            if not is_malformed:
                try:
                    time_val = int(parts[0])
                except (ValueError, IndexError): 
                    is_malformed = True
            
            if not is_malformed:
                # Check if we have enough fields and operation is valid
                if len(parts) < 4:
                    is_malformed = True
                else:
                    op_part_check = parts[3].split(":", 1)[0].upper()
                    if op_part_check not in VALID_OPS:
                        is_malformed = True

            if is_malformed:
                normalized.append({"is_malformed": True, "line": orig})
                continue
            
            # parts: time | rid | ent | op[:txid] | operand_chain
            # Handle cases where fields might be empty after stripping
            # If record_id is empty, it's still valid (empty fields are allowed)
            record_id = parts[1] if len(parts) > 1 else ""
            entity = parts[2] if len(parts) > 2 else ""
            op_part = parts[3] if len(parts) > 3 else ""
            txid = None
            if ":" in op_part:
                op_name, txid = op_part.split(":", 1)
            else:
                op_name = op_part
            
            # Capture all parts from index 4 onwards
            operand_chain = "|".join(parts[4:]) if len(parts) > 4 else ""
            
            normalized.append({
                "is_malformed": False,
                "time": time_val,
                "record_id": record_id,
                "entity": entity,
                "operation": op_name.upper(),
                "txid": txid,
                "operand_chain": operand_chain,
                "line": orig
            })

        # R2 - Duplicate Resolution
        # Key by record_id
        by_rid = defaultdict(list)
        for r in normalized:
            if not r["is_malformed"]:
                by_rid[r["record_id"]].append(r)
        
        final_candidates = []
        rid_map = {}
        for rid, candidates in by_rid.items():
            # Prioritize OPEN, then earliest time, then raw line lexicographical
            candidates.sort(key=lambda x: (0 if x["operation"] == "OPEN" else 1, x["time"], x["line"]))
            chosen = candidates[0]
            rid_map[rid] = chosen
            final_candidates.append(chosen)

        # Identify TXIDs from malformed lines (R3)
        dead_txids = set()
        for r in normalized:
            if r["is_malformed"]:
                parts = r["line"].strip().split("|")
                if len(parts) >= 4:
                    op_part = parts[3].strip()
                    if ":" in op_part:
                        _, txid = op_part.split(":", 1)
                        txid = txid.split("|")[0].strip() # Handle possible extra pipes
                        dead_txids.add(txid)

        # Determine which entities need repair-open ONCE, based on ALL final candidates
        # This must be done BEFORE simulation to ensure deterministic counter starting at 1
        all_entities_final = set(r["entity"] for r in final_candidates)
        entities_with_open_final = set(r["entity"] for r in final_candidates if r["operation"] == "OPEN")
        missing_open_final = all_entities_final - entities_with_open_final
        
        # Create all synthetic repair-open records deterministically
        # Sort entities to ensure deterministic ordering
        repair_open_records = []
        repair_open_n = 1
        for ent in sorted(missing_open_final):
            # Find earliest time this entity appears
            entity_recs = [r for r in final_candidates if r["entity"] == ent]
            if entity_recs:
                earliest_t = min(r["time"] for r in entity_recs)
                synth = {
                    "time": earliest_t - 1,
                    "record_id": f"repair-open-{repair_open_n}",
                    "entity": ent,
                    "operation": "OPEN",
                    "txid": None,
                    "operand_chain": "0",
                    "is_synthetic": True,
                    "line": ""  # Synthetic records don't have original line
                }
                repair_open_records.append(synth)
                repair_open_n += 1
        
        # Add repair-open records to final_candidates so they're included in simulation
        final_candidates.extend(repair_open_records)

        def run_simulation(excluded_txids):
            states = {} # entity -> state
            opened = set()
            closed = set()
            failed_txids_in_iteration = set()  # Track transactions that failed in this iteration
            
            # All available records (exclude malformed and excluded transactions)
            recs = [r for r in final_candidates if r["txid"] not in excluded_txids and not r.get("is_malformed", False)]
            
            # Sort globally
            recs.sort(key=lambda x: (x["time"], x["entity"], x["record_id"]))
            
            timeline = sorted(list(set([r["time"] for r in recs] + [t for t in range(0, 5000) if t % 100 == 0])))
            
            events_by_time = defaultdict(list)
            for r in recs:
                events_by_time[r["time"]].append(r)
            
            # Group records by transaction ID for processing overlapping transactions
            tx_groups = defaultdict(list)
            standalone_recs = []
            for r in recs:
                if r["txid"]:
                    tx_groups[r["txid"]].append(r)
                else:
                    standalone_recs.append(r)
            
            # Calculate earliest time for each transaction (for processing order)
            tx_earliest_time = {}
            for txid, tx_recs in tx_groups.items():
                if tx_recs:
                    tx_earliest_time[txid] = min(r["time"] for r in tx_recs)
            
            # Track which transactions have been processed
            processed_txids = set()
            
            observed_outputs = []
            
            # Repair-open records are already in final_candidates, so they'll be in recs
            # No need to create them again here
            
            for t in timeline:
                # I3: Epoch Decay
                if t % 100 == 0:
                    for ent in sorted(list(states.keys())):
                        if ent in opened and ent not in closed:
                            states[ent] = math.floor(states[ent] * 0.95)
                            # Apply state clamping as per instruction
                            states[ent] = max(0, min(MAX_STATE, states[ent]))
                
                # Process standalone records FIRST at this timestamp (to establish baseline state)
                # Then process transactions that depend on this state
                standalone_at_t = [r for r in standalone_recs if r["time"] == t]
                standalone_at_t.sort(key=lambda x: (x["entity"], x["record_id"]))
                
                for r in standalone_at_t:
                    ent = r["entity"]
                    op = r["operation"]
                    
                    # Lifecycle checks
                    if op == "OPEN":
                        if ent in opened:
                            continue
                        opened.add(ent)
                        states[ent] = 0
                        observed_outputs.append((t, ent, r["record_id"], "OPEN", 0))
                        continue
                    
                    if ent not in opened or ent in closed:
                        continue
                    
                    # Process operation
                    if op == "XFER":
                        try:
                            if "|" in r["operand_chain"]:
                                target, val_str = r["operand_chain"].split("|", 1)
                                target = target.strip()
                                val_str = val_str.strip()
                            else:
                                continue
                            val = int(val_str)
                        except:
                            continue
                            
                        if target not in opened or target in closed:
                            continue
                        
                        # Calculate actual amount transferred
                        source_available = states.get(ent, 0)
                        source_limit = min(source_available, val)
                        target_capacity = MAX_STATE - states.get(target, 0)
                        actual = min(source_limit, val, target_capacity)
                        states[ent] = max(0, states[ent] - actual)
                        states[target] = min(MAX_STATE, states.get(target, 0) + actual)
                        observed_outputs.append((t, ent, r["record_id"], "XFER", actual))
                        
                    elif op == "SYNC":
                        target = r["operand_chain"].strip()
                        if target not in opened or target in closed:
                            continue
                        # SYNC: Set source state to match target, with clamping
                        target_state = states.get(target, 0)
                        states[ent] = max(0, min(MAX_STATE, target_state))
                        observed_outputs.append((t, ent, r["record_id"], "SYNC", states[ent]))
                        
                    elif op == "ASSERT":
                        try:
                            val = int(r["operand_chain"])
                        except:
                            continue
                        if states.get(ent, 0) != val:
                            continue
                        # ASSERT produces no output
                        
                    elif op == "CLOSE":
                        closed.add(ent)
                        observed_outputs.append((t, ent, r["record_id"], "CLOSE", states[ent]))
                        
                    elif op in ("ADD", "SUB", "MUL", "SET"):
                        try:
                            val = int(r["operand_chain"]) if r["operand_chain"] else 0
                        except:
                            val = 0
                        
                        if op == "ADD": states[ent] = min(MAX_STATE, states[ent] + val)
                        elif op == "SUB": states[ent] = max(0, states[ent] - val)
                        elif op == "MUL": states[ent] = min(MAX_STATE, states[ent] * val)
                        elif op == "SET": states[ent] = max(0, min(MAX_STATE, val))
                        observed_outputs.append((t, ent, r["record_id"], op, states[ent]))
                
                # NOW process transactions whose earliest record time is at this timestamp
                # Requirement 4: Transactions processed in chronological order by earliest record time
                txs_at_time = {}
                for txid, tx_recs in tx_groups.items():
                    if txid not in excluded_txids and txid not in processed_txids:
                        # Check if this is the earliest time for this transaction
                        if tx_earliest_time.get(txid) == t:
                            # Process ALL records for this transaction (not just at time t)
                            # Sort all records by time, then entity, then record_id
                            all_tx_recs = sorted(tx_recs, key=lambda x: (x["time"], x["entity"], x["record_id"]))
                            txs_at_time[txid] = all_tx_recs
                            processed_txids.add(txid)
                
                # Sort transactions by txid (lexicographic) for same timestamp
                # Requirement 4: At same timestamp, use lexicographic order of txid
                sorted_txids = sorted(txs_at_time.keys())
                
                # Process each transaction group atomically
                for txid in sorted_txids:
                    all_tx_recs = txs_at_time[txid]
                    # Try to process all records in this transaction
                    # Take snapshot BEFORE processing any records in this transaction
                    tx_failed = False
                    tx_outputs = []
                    tx_states_snapshot = dict(states)  # Deep copy for rollback
                    tx_opened_snapshot = set(opened)  # Deep copy
                    tx_closed_snapshot = set(closed)  # Deep copy
                    
                    # Process all records in this transaction atomically in chronological order
                    # All records in a transaction are processed together when we reach the
                    # transaction's earliest timestamp, regardless of their individual timestamps
                    for r in all_tx_recs:
                        r_time = r["time"]
                        ent = r["entity"]
                        op = r["operation"]
                        
                        # Lifecycle checks
                        if op == "OPEN":
                            if ent in opened: # Already opened
                                tx_failed = True
                                break
                            opened.add(ent)
                            if ent not in states:
                                states[ent] = 0
                            tx_outputs.append((r_time, ent, r["record_id"], "OPEN", 0))
                            continue
                        
                        if ent not in opened or ent in closed:
                            tx_failed = True
                            break
                        
                        # Ensure state exists for entity (should exist if opened, but be safe)
                        if ent not in states:
                            states[ent] = 0
                        
                        # Logic Failures
                        if op == "XFER":
                            # operand: target|val
                            try:
                                # Split once on |
                                if "|" in r["operand_chain"]:
                                    target, val_str = r["operand_chain"].split("|", 1)
                                    target = target.strip()
                                    val_str = val_str.strip()
                                else:
                                    tx_failed = True
                                    break
                                val = int(val_str)
                            except:
                                tx_failed = True
                                break
                                
                            if target not in opened or target in closed:
                                tx_failed = True
                                break
                            
                            # Ensure target state is initialized
                            if target not in states:
                                states[target] = 0
                            
                            # Calculate actual amount transferred
                            # Source-side clamping: if source has less than requested, transfer entire source state
                            # Ensure source state exists (should exist if entity was opened, but be safe)
                            if ent not in states:
                                states[ent] = 0
                            source_available = states[ent]
                            if source_available < 0:
                                source_available = 0
                            source_limit = min(source_available, val)
                            # Target-side clamping: if target would exceed 1M, transfer only enough to bring to 1M
                            # Target state is already initialized above
                            target_state = states[target]
                            if target_state < 0:
                                target_state = 0
                            target_capacity = MAX_STATE - target_state
                            # Actual transfer is minimum of source limit, requested amount, and target capacity
                            actual = min(source_limit, val, target_capacity)
                            # Update states directly - these are the actual state values after the transfer
                            states[ent] = max(0, source_available - actual)
                            states[target] = min(MAX_STATE, target_state + actual)
                            # Output XFER with actual amount transferred (not requested amount)
                            # Tuple format: (time, entity, record_id, operation, operand)
                            tx_outputs.append((r_time, ent, r["record_id"], "XFER", actual))
                            # Continue to next record in transaction
                            continue
                            
                        elif op == "SYNC":
                            target = r["operand_chain"].strip()
                            if target not in opened or target in closed:
                                tx_failed = True
                                break
                            # SYNC: Set source state to match target, with clamping
                            target_state = states.get(target, 0)
                            states[ent] = max(0, min(MAX_STATE, target_state))
                            tx_outputs.append((r_time, ent, r["record_id"], "SYNC", states[ent]))
                            
                        elif op == "ASSERT":
                            try:
                                val = int(r["operand_chain"])
                            except:
                                tx_failed = True
                                break
                            # Ensure state exists (should exist if entity was opened)
                            # State may have been modified by previous operations in same transaction
                            if ent not in states:
                                states[ent] = 0
                            # Get the current state after all previous operations in this transaction
                            current_state = states[ent]
                            if current_state != val:
                                tx_failed = True
                                break
                            # ASSERT produces no output - just continue to next record
                            continue
                            
                        elif op == "CLOSE":
                            closed.add(ent)
                            tx_outputs.append((r_time, ent, r["record_id"], "CLOSE", states[ent]))
                            
                        elif op in ("ADD", "SUB", "MUL", "SET"):
                            try:
                                val = int(r["operand_chain"]) if r["operand_chain"] else 0
                            except:
                                val = 0
                            
                            if op == "ADD": states[ent] = min(MAX_STATE, states[ent] + val)
                            elif op == "SUB": states[ent] = max(0, states[ent] - val)
                            elif op == "MUL": states[ent] = min(MAX_STATE, states[ent] * val)
                            elif op == "SET": states[ent] = max(0, min(MAX_STATE, val))
                            tx_outputs.append((r_time, ent, r["record_id"], op, states[ent]))
                    
                    if tx_failed:
                        # Rollback transaction
                        states = dict(tx_states_snapshot)
                        opened = set(tx_opened_snapshot)
                        closed = set(tx_closed_snapshot)
                        # Mark this transaction as failed - will be excluded in next iteration
                        failed_txids_in_iteration.add(txid)
                    else:
                        # Transaction succeeded, commit outputs
                        observed_outputs.extend(tx_outputs)
            
            # Final R7 - Missing CLOSE
            # Calculate last_global_operation_time from output records, excluding repair-close records
            # (repair-close records are synthetic and inserted after this calculation)
            non_repair_close_outputs = [o for o in observed_outputs if not o[2].startswith("repair-close-")]
            last_op_time = max([o[0] for o in non_repair_close_outputs]) if non_repair_close_outputs else 0
            for ent in sorted(list(opened)):
                if ent not in closed:
                    # Final state
                    final_s = states[ent]
                    observed_outputs.append((last_op_time + 1, ent, f"repair-close-{ent}", "CLOSE", final_s))
            
            return None, observed_outputs

        # Outer simulation loop to handle cascading dependencies
        current_dead = dead_txids.copy()
        max_iterations = 100  # Prevent infinite loops
        iteration = 0
        final_outputs = None
        
        while iteration < max_iterations:
            iteration += 1
            failed_txid, result = run_simulation(current_dead)
            if failed_txid:
                if failed_txid in current_dead:
                    # Already marked as dead, no new failures
                    # Use the last result
                    if result:
                        final_outputs = result
                    break
                # Mark failed transaction
                current_dead.add(failed_txid)
                # Check for dependent transactions that reference entities modified by failed transaction
                # Requirement 4: Transaction rollback is transitive - if tx_A depends on tx_B and tx_B fails,
                # tx_A must also be invalid if it references entities modified by tx_B
                failed_tx_recs = [r for r in final_candidates if r.get("txid") == failed_txid]
                entities_modified_by_failed = set()
                entities_referenced_by_failed = set()
                
                for r in failed_tx_recs:
                    # Entities modified by failed transaction
                    if r["operation"] in ("ADD", "SUB", "MUL", "SET", "XFER", "SYNC", "OPEN", "CLOSE"):
                        entities_modified_by_failed.add(r["entity"])
                    if r["operation"] == "XFER":
                        # XFER modifies target entity too
                        if "|" in r.get("operand_chain", ""):
                            target = r["operand_chain"].split("|", 1)[0].strip()
                            entities_modified_by_failed.add(target)
                    # Entities referenced by failed transaction (for dependency detection)
                    if r["operation"] in ("XFER", "SYNC"):
                        if "|" in r.get("operand_chain", ""):
                            target = r["operand_chain"].split("|", 1)[0].strip()
                            entities_referenced_by_failed.add(target)
                        else:
                            target = r.get("operand_chain", "").strip()
                            if target:
                                entities_referenced_by_failed.add(target)
                
                # Find transactions that depend on entities modified by failed transaction
                # A transaction depends on failed transaction if it references (via XFER/SYNC) entities
                # that were modified by the failed transaction
                dependent_txids = set()
                for r in final_candidates:
                    if r.get("txid") and r["txid"] not in current_dead:
                        txid = r["txid"]
                        if txid not in dependent_txids:
                            # Check if this transaction references entities modified by failed transaction
                            if r["operation"] in ("XFER", "SYNC"):
                                if "|" in r.get("operand_chain", ""):
                                    target = r["operand_chain"].split("|", 1)[0].strip()
                                else:
                                    target = r.get("operand_chain", "").strip()
                                if target in entities_modified_by_failed:
                                    # This transaction depends on failed transaction
                                    dependent_txids.add(txid)
                
                # Mark dependent transactions as dead
                current_dead.update(dependent_txids)
                
                continue
            else:
                # Success! No transaction failures
                final_outputs = result
                break
        
        # Ensure final_outputs is set (should be set in success case above)
        if 'final_outputs' not in locals() or final_outputs is None:
            # If we exhausted iterations without success, use last result
            final_outputs = result if result else []
        
        # Sort and Write
        # Sort by time (ascending), then entity (lexicographic), then record_id (lexicographic)
        final_outputs.sort(key=lambda x: (x[0], x[1], x[2]))
        out_lines = [f"{o[0]}|{o[2]}|{o[1]}|{o[3]}|{o[4]}" for o in final_outputs]
        # Always create output file, even if empty
        if out_lines:
            OUTPUT_FILE.write_text("\n".join(out_lines) + "\n")
        else:
            OUTPUT_FILE.write_text("")

    except Exception as e:
        print(f"FATAL: {e}")
        sys.exit(1)

main()
PYTHON_SCRIPT

echo "Simulation completed."
echo "=== Oracle Completed ==="
