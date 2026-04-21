# State Ledger Reconstruction

Reconstruct a consistent state ledger from a corrupted log at `/app/ledger.log`. Write the output to `/app/output.txt`.

You'll need to handle duplicate records, nested transaction rollbacks, periodic state decay, entity lifecycle rules, and inter-entity synchronization.

## Environment

- Input: `/app/ledger.log` (read-only)
- Output: `/app/output.txt`
- Python 3.13 standard library only
- No network, no forbidden modules (`socket`, `urllib`, `requests`, `http.client`, `random`)
- Entity states are integers in range [0, 1,000,000]
- Output must be deterministic (bit-for-bit identical across runs)

## Input Format

Each line in `/app/ledger.log` is pipe-delimited: `time|record_id|entity|operation[:txid]|operand[|additional_fields]`

UTF-8 encoding, LF line endings.

## Normalization

For each line:
1. Strip leading/trailing whitespace from the entire line
2. Collapse multiple consecutive pipes (`||`, `|||`, etc.) to a single `|`
3. Split by pipes to get fields
4. Strip whitespace from each individual field
5. Discard lines with fewer than 4 fields after normalization

Keep the original raw line for tie-breaking during deduplication.

## Deduplication

For each unique `record_id`, keep exactly one record. Priority order:
1. Records with `operation` = `OPEN` (prefer smallest `time`, then lexicographic raw line)
2. Among non-OPEN: smallest `time`
3. Same time: lexicographically smallest raw line (byte-for-byte)

## Output Sorting

Sort by:
1. `time` (ascending, numeric)
2. `entity` (ascending, lexicographic)
3. `record_id` (ascending, lexicographic)

## State Decay

At every timestamp divisible by 100 (0, 100, 200, 300, ...):
- Before processing any records at that timestamp
- For every entity currently OPEN (opened but not closed):
  - Reduce state by 5%: `new_state = floor(old_state * 0.95)`
  - Clamp to [0, 1,000,000]
- Decay is cumulative if entity stays OPEN through multiple epochs
- Decay happens before operations at that timestamp

## Transactions

Records can have transaction IDs like `operation:txid` (e.g., `ADD:tx_v1`). All records with the same `txid` form a transaction group.

Transactions are atomic - all succeed or all fail. If any record in a transaction fails, the entire transaction is discarded.

Failure conditions:
- Malformed record (violates lifecycle rules, invalid operation syntax)
- Lifecycle violation (operation on non-OPEN entity, except OPEN itself)
- Reference failure (XFER/SYNC references non-OPEN target)
- Assertion failure (ASSERT finds state != expected value)

Standalone records (no `:txid`) are processed independently.

Transaction processing order: by earliest record time within group, then lexicographic transaction ID for same timestamp.

Overlapping transactions: if `tx_A` at time T modifies entity E, and `tx_B` at time T (processed after `tx_A` if `tx_B` > `tx_A`) references E, `tx_B` sees `tx_A`'s changes if `tx_A` succeeds. If `tx_A` fails, `tx_B` sees state as if `tx_A` never executed.

Cascading rollback: if `tx_B` depends on `tx_A` and `tx_A` fails, `tx_B` must roll back if it references entities modified by `tx_A`.

## Entity Lifecycle

Every entity must have exactly one `OPEN` and exactly one `CLOSE` in the output.

First operation for each entity must be `OPEN`. Last operation must be `CLOSE`. No operations after `CLOSE`.

Synthetic OPEN repair: if an entity is modified before being opened, insert synthetic `OPEN` record:
- `record_id = "repair-open-N"` where N is a global counter (1, 2, 3, ...)
- `time = first_operation_time - 1`
- `entity = entity_name`
- `operation = OPEN`
- `operand = 0`

Synthetic CLOSE repair: if entity remains OPEN after all non-synthetic records:
- `record_id = "repair-close-{entity}"`
- `time = last_global_operation_time + 1` (from final output records, excluding synthetic CLOSE)
- `entity = entity_name`
- `operation = CLOSE`
- `operand = final_state_at_closure`

## Operations

- `OPEN`: Initialize state to 0, entity becomes OPEN. Output operand: `0`
- `ADD val`: `new_state = current_state + val`, clamp to [0, 1,000,000]. Output operand: resulting state
- `SUB val`: `new_state = current_state - val`, clamp to [0, 1,000,000]. Output operand: resulting state
- `MUL val`: `new_state = current_state * val`, clamp to [0, 1,000,000]. Output operand: resulting state
- `SET val`: `new_state = val`, clamp to [0, 1,000,000]. Output operand: resulting state
- `XFER target|val`: Transfer `val` from source to `target` entity
  - Parse operand as `target|val`
  - If source state < `val`, transfer entire source state (source becomes 0)
  - If target state + `val` > 1,000,000, transfer only enough to bring target to 1,000,000
  - Actual transfer = min(source_available, requested, target_capacity)
  - Output operand: actual amount transferred
- `SYNC target`: Set source state = target state, clamp to [0, 1,000,000]. Output operand: resulting source state
- `CLOSE`: Freeze entity. Output operand: final state at closure
- `ASSERT val`: Verify state == val (exact integer equality). Don't output this operation.

## State Clamping

All entity states must stay in [0, 1,000,000]. After any state-modifying operation, clamp immediately:
- If state < 0, set to 0
- If state > 1,000,000, set to 1,000,000

## Output Format

Each line: `time|record_id|entity|operation|operand` (exactly 5 fields, all non-empty)

- `time`: non-negative integer (as string)
- `record_id`: non-empty string
- `entity`: non-empty string
- `operation`: one of OPEN, ADD, SUB, MUL, SET, CLOSE, XFER, SYNC (no `:txid` markers)
- `operand`: integer (as string)

Remove `:txid` markers from operations. Don't output `ASSERT` operations.

UTF-8 encoding, LF line endings.

## Error Handling

- Missing input file: undefined behavior (assume it exists)
- Empty input: output may be empty or contain only synthetic repairs
- Malformed lines: discard silently (fewer than 4 fields after normalization)
- Invalid operations: cause transaction rollback (if in transaction) or discard (if standalone)
- Missing target entities: cause transaction rollback or discard
- State overflow/underflow: clamp automatically to [0, 1,000,000]
- Duplicate record IDs: resolved by deduplication rules
- Circular dependencies: dependent transactions roll back if dependencies fail

## Determinism

Output must be bit-for-bit identical across runs. No system clock, random numbers, or file system ordering dependencies. All sorting must be deterministic. Synthetic repair counters increment deterministically based on discovery order.
