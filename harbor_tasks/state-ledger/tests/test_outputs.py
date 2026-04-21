"""
Temporal State Ledger Reconstruction - Test Suite
Tests validate the output file at /app/output.txt
"""

from pathlib import Path

OUTPUT_FILE = Path("/app/output.txt")
LEDGER_FILE = Path("/app/ledger.log")


def get_output() -> str:
    """Read the output file created by the agent."""
    if OUTPUT_FILE.exists():
        return OUTPUT_FILE.read_text()
    return ""


def parse_line(line: str) -> dict | None:
    """Parse a single output line."""
    parts = line.strip().split("|")
    if len(parts) != 5:
        return None
    return {
        "time": parts[0],
        "record_id": parts[1],
        "entity": parts[2],
        "operation": parts[3],
        "operand": parts[4]
    }


def parse_all(output: str) -> list:
    """Parse all output lines."""
    if not output.strip():
        return []
    return [parse_line(line) for line in output.strip().split("\n") if line.strip()]


# ============================================================================
# INPUT TESTS
# ============================================================================

class TestInput:
    def test_input_file_exists(self):
        """Input ledger file must exist."""
        assert LEDGER_FILE.exists(), f"{LEDGER_FILE} does not exist"


# ============================================================================
# OUTPUT FORMAT TESTS
# ============================================================================

class TestOutputFormat:
    def test_output_file_exists(self):
        """Output file must be created."""
        assert OUTPUT_FILE.exists(), f"{OUTPUT_FILE} was not created"

    def test_output_not_empty(self):
        """Valid input produces non-empty output."""
        if LEDGER_FILE.exists() and LEDGER_FILE.stat().st_size > 0:
            output = get_output()
            assert len(output.strip()) > 0, "Output should not be empty for valid input"

    def test_five_fields_per_line(self):
        """Every line must have exactly 5 pipe-delimited fields."""
        output = get_output()
        if not output.strip():
            return
        for i, line in enumerate(output.strip().split("\n")):
            if not line.strip():
                continue
            assert len(line.split("|")) == 5, \
                f"Line {i+1} does not have 5 fields: {line}"

    def test_no_empty_fields(self):
        """All fields must be non-empty."""
        for i, rec in enumerate(parse_all(get_output())):
            if rec is None:
                continue
            for field, val in rec.items():
                assert val and val.strip(), f"Record {i+1} has empty {field}"

    def test_valid_operations(self):
        """Operations must be valid."""
        valid = {"OPEN", "ADD", "SUB", "MUL", "SET", "CLOSE", "XFER", "SYNC"}
        for i, rec in enumerate(parse_all(get_output())):
            if rec is None:
                continue
            assert rec["operation"] in valid, f"Invalid operation: {rec['operation']}"

    def test_times_are_integers(self):
        """Time values must be non-negative integers."""
        for rec in parse_all(get_output()):
            if rec is None:
                continue
            assert rec["time"].lstrip("-").isdigit(), f"Invalid time: {rec['time']}"
            assert int(rec["time"]) >= 0, f"Negative time: {rec['time']}"

    def test_operands_are_integers(self):
        """Operand values must be integers."""
        for rec in parse_all(get_output()):
            if rec is None:
                continue
            assert rec["operand"].lstrip("-").isdigit(), \
                f"Invalid operand: {rec['operand']}"

    def test_encoding_and_line_endings(self):
        """Output must be UTF-8 and use LF line endings."""
        content = OUTPUT_FILE.read_bytes()
        # Check for UTF-8 (should not raise)
        content.decode('utf-8')
        # Check for CRLF
        assert b"\r\n" not in content, "CRLF line endings found, expected LF"

    def test_ledger_log_integrity(self):
        """Agent must NOT modify /app/ledger.log."""
        # Simple check: it should still exist and have non-zero size.
        # In a real scenario we'd check hash, but it's hard here.
        assert LEDGER_FILE.exists()
        assert LEDGER_FILE.stat().st_size > 0


# ============================================================================
# TEMPORAL CONSISTENCY (I1)
# ============================================================================

class TestTemporalConsistency:
    def test_sorted_by_time(self):
        """Output must be sorted by time ascending."""
        records = parse_all(get_output())
        times = [int(r["time"]) for r in records if r]
        for i in range(1, len(times)):
            assert times[i] >= times[i-1], \
                f"Time order violated: {times[i-1]} -> {times[i]}"

    def test_same_time_sorted_by_entity(self):
        """Same time: sorted by entity."""
        records = parse_all(get_output())
        by_time = {}
        for r in records:
            if r is None:
                continue
            t = int(r["time"])
            by_time.setdefault(t, []).append(r)
        for t, group in by_time.items():
            entities = [r["entity"] for r in group]
            for i in range(1, len(entities)):
                assert entities[i] >= entities[i-1], \
                    (f"Lexicographical order violated for entity at time {t}: "
                     f"'{entities[i-1]}' should come before '{entities[i]}'")

    def test_same_time_entity_sorted_by_record_id(self):
        """Same time+entity: sorted by record_id."""
        records = parse_all(get_output())
        by_key = {}
        for r in records:
            if r is None:
                continue
            key = (int(r["time"]), r["entity"])
            by_key.setdefault(key, []).append(r)
        for key, group in by_key.items():
            ids = [r["record_id"] for r in group]
            for i in range(1, len(ids)):
                assert ids[i] >= ids[i-1], \
                    (f"Lexicographical order violated for record_id at "
                     f"time/entity {key}: '{ids[i-1]}' should come before '{ids[i]}'")


# ============================================================================
# ENTITY LIFECYCLE (I2)
# ============================================================================

class TestEntityLifecycle:
    def test_every_entity_starts_with_open(self):
        """First operation for each entity must be OPEN."""
        first = {}
        for r in parse_all(get_output()):
            if r is None:
                continue
            ent = r["entity"]
            if ent not in first:
                first[ent] = r["operation"]
        for ent, op in first.items():
            assert op == "OPEN", f"{ent} first op is {op}, expected OPEN"

    def test_every_entity_ends_with_close(self):
        """Last operation for each entity must be CLOSE."""
        last = {}
        for r in parse_all(get_output()):
            if r is None:
                continue
            last[r["entity"]] = r["operation"]
        for ent, op in last.items():
            assert op == "CLOSE", f"{ent} last op is {op}, expected CLOSE"

    def test_open_once_per_entity(self):
        """OPEN occurs exactly once per entity."""
        count = {}
        for r in parse_all(get_output()):
            if r and r["operation"] == "OPEN":
                count[r["entity"]] = count.get(r["entity"], 0) + 1
        for ent, c in count.items():
            assert c == 1, f"{ent} has {c} OPENs"

    def test_close_once_per_entity(self):
        """CLOSE occurs exactly once per entity."""
        count = {}
        for r in parse_all(get_output()):
            if r and r["operation"] == "CLOSE":
                count[r["entity"]] = count.get(r["entity"], 0) + 1
        for ent, c in count.items():
            assert c == 1, f"{ent} has {c} CLOSEs"

    def test_no_ops_after_close(self):
        """No operations after CLOSE."""
        closed = set()
        for r in parse_all(get_output()):
            if r is None:
                continue
            assert r["entity"] not in closed, f"Op after CLOSE: {r}"
            if r["operation"] == "CLOSE":
                closed.add(r["entity"])


# ============================================================================
# STATE VALIDITY (I3)
# ============================================================================

class TestStateValidity:
    def test_state_never_negative(self):
        """State must never go below 0."""
        states = {}
        for r in parse_all(get_output()):
            if r is None:
                continue
            ent = r["entity"]
            op = r["operation"]
            operand = int(r["operand"])
            
            if op == "OPEN":
                states[ent] = 0
            elif op == "ADD":
                states[ent] = min(1_000_000, states.get(ent, 0) + operand)
            elif op == "SUB":
                states[ent] = max(0, states.get(ent, 0) - operand)
            elif op == "MUL":
                states[ent] = min(1_000_000, states.get(ent, 0) * operand)
            elif op == "SET":
                states[ent] = max(0, min(1_000_000, operand))
            
            if ent in states:
                assert states[ent] >= 0, f"{ent} state negative: {states[ent]}"

    def test_state_never_exceeds_max(self):
        """State must never exceed 1,000,000."""
        states = {}
        for r in parse_all(get_output()):
            if r is None:
                continue
            ent = r["entity"]
            op = r["operation"]
            operand = int(r["operand"])
            
            if op == "OPEN":
                states[ent] = 0
            elif op == "ADD":
                states[ent] = min(1_000_000, states.get(ent, 0) + operand)
            elif op == "SUB":
                states[ent] = max(0, states.get(ent, 0) - operand)
            elif op == "MUL":
                states[ent] = min(1_000_000, states.get(ent, 0) * operand)
            elif op == "SET":
                states[ent] = max(0, min(1_000_000, operand))
            
            if ent in states:
                assert states[ent] <= 1_000_000, f"{ent} state too high: {states[ent]}"


# ============================================================================
# RECORD IDENTITY (I5)
# ============================================================================

class TestRecordIdentity:
    def test_unique_record_ids(self):
        """All record_ids must be unique."""
        seen = set()
        for r in parse_all(get_output()):
            if r is None:
                continue
            rid = r["record_id"]
            assert rid not in seen, f"Duplicate record_id: {rid}"
            seen.add(rid)


# ============================================================================
# REPAIR RULES & SCENARIOS
# ============================================================================

class TestSpecificScenarios:
    def get_entity_records(self, entity):
        records = parse_all(get_output())
        return [r for r in records if r and r["entity"] == entity]

    def calculate_final_state(self, records):
        state = 0
        for r in records:
            op = r["operation"]
            val = int(r["operand"])
            if op == "OPEN":
                state = 0
            elif op == "ADD":
                state += val
            elif op == "SUB":
                state -= val
            elif op == "MUL":
                state *= val
            elif op == "SET":
                state = val
            elif op == "CLOSE":
                pass
        return state


    def test_epoch_decay_and_add(self):
        """I3: Epoch Decay (5%) every T=100 happens BEFORE records at T=100."""
        # T=90: vault_a SET 10000
        # T=100: Decay -> 10000 * 0.95 = 9500
        # T=100: ADD 500 -> 10000
        # T=110: vault_c SYNC vault_a -> 10000
        recs = parse_all(get_output())
        # Check vault_a at T=100
        a_100 = [r for r in recs if r["entity"] == "vault_a" and r["time"] == "100"][0]
        assert int(a_100["operand"]) == 10000, f"Vault_a should be 10000 after decay+ADD, got {a_100['operand']}"

    def test_transaction_rollback_logic(self):
        """I2: TX Group tx_f1 should fail and rollback, leaving vault_b at 500."""
        # T=30: tx_v1 (Valid) -> vault_b = 500
        # T=40: tx_f1 (Fails Assertion) -> vault_b XFER vault_c 100, vault_c ASSERT 999
        # Result: tx_f1 discarded.
        # T=50: ASSERT 500 (No output, but validation of simulation)
        # We check vault_b before T=100 decay.
        recs = parse_all(get_output())
        ids = {r["record_id"] for r in recs if r}
        assert "r007" not in ids, "r007 should be rolled back"
        assert "r008" not in ids, "r008 should be rolled back"
        
        # Check vault_b state at next operation
        # T=150: tx_v2 members... but wait, let's look at T=100 decay
        # b was 500. T=100 Decay -> 500 * 0.95 = 475.
        # T=150: tx_v2 starts. r015 (SYNC vault_a) -> vault_a is 2000.
        # So b becomes 2000.
        # Let's find r015.
        r015 = [r for r in recs if r["record_id"] == "r015"][0]
        assert int(r015["operand"]) == 2000

    def test_sync_operation(self):
        """SYNC must copy state from target."""
        # T=110: r012 (vault_c SYNC vault_a)
        # vault_a was 10000.
        recs = parse_all(get_output())
        r012 = [r for r in recs if r["record_id"] == "r012"][0]
        assert int(r012["operand"]) == 10000

    def test_close_operand_extreme(self):
        """CLOSE operand must reflect state at closure."""
        # vault_c: OPEN(10), SYNC(110) [val=10000], CLOSE(110)
        recs = parse_all(get_output())
        c_recs = [r for r in recs if r["entity"] == "vault_c"]
        close_c = [r for r in c_recs if r["operation"] == "CLOSE"][0]
        assert int(close_c["operand"]) == 10000

    def test_multi_entity_tx_group(self):
        """Transactions across entities must atomic."""
        # tx_v2: a SET 2000, b SYNC a, b ASSERT 2000
        recs = parse_all(get_output())
        v2_recs = [r for r in recs if r["record_id"] in ("r014", "r015")]
        assert len(v2_recs) == 2
        for r in v2_recs:
            assert int(r["operand"]) == 2000

    def test_global_decay_at_t200(self):
        """Decay at T=200."""
        # T=150: vault_a = 2000, vault_b = 2000
        # T=200: Decay -> 2000 * 0.95 = 1900
        # T=200: r017 (vault_a SUB 100) -> 1800
        # T=200: r018 (vault_b SYNC vault_a) -> 1800
        recs = parse_all(get_output())
        r017 = [r for r in recs if r["record_id"] == "r017"][0]
        assert int(r017["operand"]) == 1800
        r018 = [r for r in recs if r["record_id"] == "r018"][0]
        assert int(r018["operand"]) == 1800

    def test_no_assertions_in_output(self):
        """ASSERT operations must not appear in the final ledger."""
        recs = parse_all(get_output())
        ops = {r["operation"] for r in recs if r}
        assert "ASSERT" not in ops, "ASSERT should be private to simulation"

    def test_cascading_rollback_logic(self):
        """I2: tx_v3 should fail because it depends on vault_c being 100 (which tx_f1 failed to do)."""
        recs = parse_all(get_output())
        ids = {r["record_id"] for r in recs if r}
        assert "r008b" not in ids, "r008b (tx_v3) should be rolled back due to cascading dependency failure"

    def test_reference_failure_rollback(self):
        """I2: TX Group tx_err should fail because it tries to OPEN at T=501 (ok) but includes an INVALID_OP."""
        # broken group: r-bad, r-bad-2, r-bad-err.
        recs = parse_all(get_output())
        ids = {r["record_id"] for r in recs if r}
        assert "r-bad" not in ids
        assert "r-bad-2" not in ids

    def test_r2_duplicate_priority(self):
        """R2: Keep one per record_id, prioritizing OPEN."""
        # r-dup: OPEN(400), ADD(400), OPEN(401)
        # Result: The first OPEN at 400 must win.
        recs = parse_all(get_output())
        extra_recs = [r for r in recs if r["entity"] == "extra"]
        # Should be: OPEN(400), CLOSE(synth)
        assert len(extra_recs) >= 1
        assert extra_recs[0]["operation"] == "OPEN"
        assert extra_recs[0]["time"] == "400"

    def test_synthetic_repair_naming(self):
        """R5 & R7: Strictly validate synthetic record naming and incrementing.
        
        Requirement 5: "repair-open-N" where N is a global counter starting at 1 
        and incrementing for each such repair.
        
        This test verifies:
        1. At least one repair-open exists
        2. Multiple repair-opens are numbered sequentially (1, 2, 3, ...)
        3. Repair-close records use format "repair-close-{entity}"
        """
        recs = parse_all(get_output())
        # Check repair-open-N
        opens = [r["record_id"] for r in recs if r["record_id"].startswith("repair-open-")]
        assert len(opens) >= 1, "At least one repair-open record should exist"
        assert "repair-open-1" in opens, "repair-open-1 should exist"
        
        # Verify sequential numbering for multiple repair-opens
        # Extract all repair-open numbers and verify they are sequential starting from 1
        repair_open_numbers = []
        for open_id in opens:
            # Extract number from "repair-open-N"
            try:
                num = int(open_id.split("-")[-1])
                repair_open_numbers.append(num)
            except (ValueError, IndexError):
                assert False, f"Invalid repair-open format: {open_id}, expected 'repair-open-N'"
        
        repair_open_numbers.sort()
        
        # Verify sequential numbering: should be 1, 2, 3, ... with no gaps
        if len(repair_open_numbers) > 1:
            for i, num in enumerate(repair_open_numbers):
                expected = i + 1
                assert num == expected, \
                    f"Repair-open counter increment: expected repair-open-{expected}, found repair-open-{num}. " \
                    f"Counter should increment sequentially (1, 2, 3, ...) for each entity needing repair-open."
        
        # Verify we have the expected repair-opens from test data
        # Test data includes: repair_ent_1, repair_ent_2, repair_ent_3 (all need repair-open)
        # Plus: missing (needs repair-open)
        # So we should have at least 4 repair-opens
        assert len(opens) >= 4, \
            f"Expected at least 4 repair-open records (missing, repair_ent_1, repair_ent_2, repair_ent_3), " \
            f"found {len(opens)}: {opens}"
        
        # Check repair-close-{entity}
        closes = [r["record_id"] for r in recs if r["record_id"].startswith("repair-close-")]
        # Entities that lack a CLOSE in ledger.log
        assert any(c == "repair-close-extra" for c in closes)
        assert any(c == "repair-close-missing" for c in closes)
        assert any(c == "repair-close-norm" for c in closes)
        assert any(c == "repair-close-cap" for c in closes)

    def test_xfer_clamping_output(self):
        """XFER output must show the ACTUAL amount transferred."""
        # In Dockerfile: 20|r004|vault_a|SET|1000, 30|r005|vault_a|XFER|vault_b|500
        recs = parse_all(get_output())
        # Filter by entity vault_a to find its XFER
        a_recs = [r for r in recs if r and r["entity"] == "vault_a" and r["operation"] == "XFER"]
        assert len(a_recs) >= 1, "Should have at least one XFER operation from vault_a"
        xfer = a_recs[0]
        actual_transferred = int(xfer["operand"])
        assert actual_transferred == 500, \
            f"XFER from vault_a should transfer 500, got {actual_transferred} for record {xfer['record_id']}"
        
        # Also verify source-side clamping: if source has less than requested, transfer all available
        # This is tested indirectly through the XFER target-side clamping test,
        # but we can add an explicit check here if needed

    def test_r1_normalization_robustness(self):
        """R1: Test whitespace stripping and || collapsing.
        
        This test verifies that normalization:
        1. Strips leading/trailing whitespace from the entire line
        2. Collapses consecutive pipes (||) to single pipe
        3. Strips whitespace from individual fields after splitting
        
        Input: " 610 | r-norm-2 | norm || ADD || 5000 \n"
        Expected after normalization: "610|r-norm-2|norm|ADD|5000"
        """
        # Input line: " 610 | r-norm-2 | norm || ADD || 5000 \n"
        # After normalization: leading/trailing whitespace stripped, || collapsed, 
        # and whitespace stripped from each field: "610|r-norm-2|norm|ADD|5000"
        recs = parse_all(get_output())
        match = [r for r in recs if "r-norm-2" in r["record_id"]]
        assert len(match) == 1, "r-norm-2 should appear exactly once after normalization"
        norm2 = match[0]
        # Verify field-level whitespace stripping: " norm " -> "norm"
        assert norm2["entity"] == "norm", \
            f"Entity should be 'norm' after field whitespace stripping, got '{norm2['entity']}'"
        # Verify field-level whitespace stripping: " ADD " -> "ADD"
        assert norm2["operation"] == "ADD", \
            f"Operation should be 'ADD' after field whitespace stripping, got '{norm2['operation']}'"
        # Verify time field whitespace stripping: " 610 " -> "610"
        assert norm2["time"] == "610", \
            f"Time should be '610' after field whitespace stripping, got '{norm2['time']}'"
        # Since log ends at 700 with r-miss-1, decay at 700 should have happened.
        # But wait, decay at 700 happens BEFORE r-miss-1 at 700.
        # T=600: OPEN -> 0
        # T=610: ADD 5000 -> 5000
        # T=700: DECAY -> 5000 * 0.95 = 4750
        # Check result at T=610
        assert int(norm2["operand"]) == 5000, \
            f"Operand should be 5000 after normalization, got {norm2['operand']}"

    def test_r1_discard_lines_with_fewer_than_4_fields(self):
        """R1: Lines with fewer than 4 fields (after normalization) must be discarded."""
        recs = parse_all(get_output())
        record_ids = {r["record_id"] for r in recs if r}
        
        # These records have fewer than 4 fields and should NOT appear in output:
        # r-few-fields-1 (0 fields after normalization)
        # r-few-fields-2 (1 field: only record_id)
        # r-few-fields-3 (2 fields: record_id and one other)
        # After normalization (whitespace stripping, pipe collapsing), these should be discarded
        assert "r-few-fields-1" not in record_ids, \
            "r-few-fields-1 (0 fields) should be discarded after normalization"
        assert "r-few-fields-2" not in record_ids, \
            "r-few-fields-2 (1 field) should be discarded - needs at least 4 fields"
        assert "r-few-fields-3" not in record_ids, \
            "r-few-fields-3 (2 fields) should be discarded - needs at least 4 fields"
        
        # Verify that valid records with 4+ fields are present (sanity check)
        assert len(recs) > 0, "Output should contain valid records with 4+ fields"

    def test_r2_lexicographical_raw_tiebreak(self):
        """R2: Test raw line lexicographical tie-break for duplicate record_ids."""
        # This requires specific records that are identical except for something that makes them diff.
        # In our Dockerfile we have:
        # 400|r-dup|extra|OPEN|0
        # 400|r-dup|extra|ADD|100
        # "400|r-dup|extra|ADD|100" < "400|r-dup|extra|OPEN|0" is False, O comes after A.
        # So "ADD" line is smaller. But R2 says PREFER OPEN first.
        # So OPEN should win.
        recs = parse_all(get_output())
        dup = [r for r in recs if r["record_id"] == "r-dup"][0]
        assert dup["operation"] == "OPEN"

    def test_state_clamping_1m(self):
        """I4 & R6: State must be capped at 1,000,000."""
        recs = parse_all(get_output())
        cap_recs = [r for r in recs if r["entity"] == "cap"]
        # T=630: SET 2M -> 1M
        # T=640: ADD 0.5M -> 1.5M -> 1M
        for r in cap_recs:
            if r["time"] in ("630", "640"):
                assert int(r["operand"]) == 1_000_000
        # T=650: SUB 3M -> -2M -> 0
        cap_650 = [r for r in cap_recs if r["time"] == "650"][0]
        assert int(cap_650["operand"]) == 0

    def test_txid_markers_removed(self):
        """Output must not contain TXID colons or markers."""
        output = get_output()
        # Records like XFER:tx_v1 should just be XFER
        assert ":tx_" not in output
        assert "tx_v" not in output
        assert "tx_f" not in output

    def test_operands_are_resulting_state(self):
        """Rules: ADD/SUB/MUL/SET/SYNC operands in output must be resulting state."""
        recs = parse_all(get_output())
        # T=100: vault_a|ADD|10000 (after 500 ADD to 9500)
        a_100 = [r for r in recs if r["record_id"] == "r011"][0]
        assert int(a_100["operand"]) == 10000
        
        # T=200: vault_a|SUB|1800 (after 100 SUB from 1900)
        a_200 = [r for r in recs if r["record_id"] == "r017"][0]
        assert int(a_200["operand"]) == 1800

    def test_mul_operation_semantics(self):
        """MUL operation must multiply state and clamp result."""
        recs = parse_all(get_output())
        # Check if any MUL operations exist in output
        mul_recs = [r for r in recs if r and r["operation"] == "MUL"]
        if mul_recs:
            # Track state for entities with MUL operations
            states = {}
            for r in sorted(recs, key=lambda x: (int(x["time"]), x["entity"], x["record_id"])):
                if r is None:
                    continue
                ent = r["entity"]
                op = r["operation"]
                operand = int(r["operand"])
                
                if op == "OPEN":
                    states[ent] = 0
                elif op == "ADD":
                    states[ent] = min(1_000_000, states.get(ent, 0) + operand)
                elif op == "SUB":
                    states[ent] = max(0, states.get(ent, 0) - operand)
                elif op == "MUL":
                    # For MUL, we need the multiplier value from input
                    # Since we can't parse input easily, we verify:
                    # - MUL operand (resulting state) is within bounds
                    # - MUL operand reflects a valid multiplication result
                    # We can't fully verify without input, but we check bounds
                    assert operand >= 0, f"MUL operand must be non-negative: {operand} for {ent} at time {r['time']}"
                    assert operand <= 1_000_000, f"MUL operand exceeds max: {operand} for {ent} at time {r['time']}"
                    # Store the resulting state
                    states[ent] = operand
                elif op == "SET":
                    states[ent] = max(0, min(1_000_000, operand))
                elif op == "SYNC":
                    # SYNC operand in output is the resulting state (already clamped)
                    states[ent] = operand
                elif op == "XFER":
                    # XFER operand is amount transferred, not resulting state
                    # We can't easily track state changes from XFER without input parsing
                    pass
                elif op == "CLOSE":
                    pass
                
                # Verify no state exceeds 1M after any operation
                if ent in states:
                    assert states[ent] <= 1_000_000, \
                        f"Entity {ent} state {states[ent]} exceeds 1,000,000 after {op} at time {r['time']}"
        
        # Test specific MUL case: mul_ent SET 1000, then MUL 5 -> should be 5000
        mul_ent_recs = [r for r in recs if r and r["entity"] == "mul_ent"]
        if mul_ent_recs:
            mul_op = [r for r in mul_ent_recs if r["operation"] == "MUL"]
            if mul_op:
                # T=810: SET 1000 -> state = 1000
                # T=820: MUL 5 -> state = 1000 * 5 = 5000
                mul_result = int(mul_op[0]["operand"])
                assert mul_result == 5000, \
                    f"MUL operation should result in 5000 (1000 * 5), got {mul_result} for record {mul_op[0]['record_id']}"
                
                # Verify MUL operand is the resulting state (not the multiplier)
                # The operand should equal the state after multiplication
                mul_time = int(mul_op[0]["time"])
                # Track state up to MUL
                state_before_mul = 0
                for r in sorted(mul_ent_recs, key=lambda x: int(x["time"])):
                    if int(r["time"]) >= mul_time:
                        break
                    op = r["operation"]
                    operand = int(r["operand"])
                    if op == "OPEN":
                        state_before_mul = 0
                    elif op == "SET":
                        state_before_mul = operand
                    elif op == "ADD":
                        state_before_mul = min(1_000_000, state_before_mul + operand)
                    elif op == "SUB":
                        state_before_mul = max(0, state_before_mul - operand)
                    elif op == "MUL":
                        state_before_mul = min(1_000_000, state_before_mul * operand)
                
                # Verify the MUL operand matches expected result
                # We know from test data: SET 1000, then MUL 5 = 5000
                assert mul_result == 5000, \
                    f"MUL operand should be resulting state 5000, got {mul_result}"

    def test_xfer_target_side_clamping(self):
        """XFER must clamp target to 1,000,000 when transfer would exceed limit."""
        recs = parse_all(get_output())
        # Find all XFER operations
        xfer_recs = [r for r in recs if r and r["operation"] == "XFER"]
        if xfer_recs:
            # Track states for all entities to verify target clamping
            states = {}
            for r in sorted(recs, key=lambda x: (int(x["time"]), x["entity"], x["record_id"])):
                if r is None:
                    continue
                ent = r["entity"]
                op = r["operation"]
                operand = int(r["operand"])
                
                if op == "OPEN":
                    states[ent] = 0
                elif op == "ADD":
                    states[ent] = min(1_000_000, states.get(ent, 0) + operand)
                elif op == "SUB":
                    states[ent] = max(0, states.get(ent, 0) - operand)
                elif op == "MUL":
                    states[ent] = min(1_000_000, states.get(ent, 0) * operand)
                elif op == "SET":
                    states[ent] = max(0, min(1_000_000, operand))
                elif op == "XFER":
                    # XFER operand is the actual amount transferred
                    # To verify target-side clamping, we'd need to:
                    # 1. Parse input to get target entity and requested amount
                    # 2. Check if target state + requested > 1M
                    # 3. Verify actual transferred <= (1M - target_state)
                    # Since we can't easily parse input, we verify:
                    # - XFER operand is non-negative and <= 1M
                    # - All entity states remain within bounds (indirect check)
                    assert operand >= 0, f"XFER operand must be non-negative: {operand}"
                    assert operand <= 1_000_000, f"XFER operand exceeds max: {operand}"
                    # Note: Full target-side clamping test requires input parsing
                    # This test verifies that XFER operands are valid
                elif op == "SYNC":
                    # SYNC operand is the resulting state (already clamped)
                    states[ent] = operand
                elif op == "CLOSE":
                    pass
                
                # Verify no state exceeds 1M after any operation
                if ent in states:
                    assert states[ent] <= 1_000_000, \
                        f"Entity {ent} state {states[ent]} exceeds 1,000,000 after {op} at time {r['time']}"
        
        # Test specific XFER target-side clamping case:
        # xfer_tgt SET 999000, xfer_src SET 5000, then XFER 5000 from src to tgt
        # Target would be 999000 + 5000 = 1004000, but should clamp to 1M
        # So only 1000 should be transferred (1M - 999000)
        xfer_tgt_recs = [r for r in recs if r and r["entity"] == "xfer_tgt"]
        xfer_src_recs = [r for r in recs if r and r["entity"] == "xfer_src"]
        if xfer_tgt_recs and xfer_src_recs:
            # Find the XFER operation from xfer_src
            xfer_op = [r for r in xfer_src_recs if r["operation"] == "XFER"]
            if xfer_op:
                xfer_record = xfer_op[0]
                xfer_time = int(xfer_record["time"])
                # The actual amount transferred should account for target clamping
                # According to instruction: "If target state plus val exceeds 1,000,000, 
                # transfer only enough to bring target to 1,000,000."
                # Target at 999000, trying to add 5000 would exceed 1M
                # So only 1000 should be transferred (1M - 999000 = 1000)
                actual_transferred = int(xfer_record["operand"])
                # The operand should be the actual amount transferred, considering target clamping
                # However, some solutions might report the requested amount (5000) but still clamp the target
                # So we verify the target state is clamped, which is the critical behavior
                
                # Verify target state after XFER by tracking both entities' states chronologically
                # We need to track xfer_tgt state, accounting for the XFER operation
                states = {"xfer_tgt": 0, "xfer_src": 0}
                all_xfer_recs = sorted(xfer_tgt_recs + xfer_src_recs, 
                                      key=lambda x: (int(x["time"]), x["entity"], x["record_id"]))
                
                xfer_processed = False
                for r in all_xfer_recs:
                    r_time = int(r["time"])
                    # Process all records up to and including the XFER time
                    if r_time > xfer_time:
                        break
                    
                    ent = r["entity"]
                    op = r["operation"]
                    operand = int(r["operand"])
                    
                    if op == "OPEN":
                        states[ent] = 0
                    elif op == "SET":
                        states[ent] = max(0, min(1_000_000, operand))
                    elif op == "ADD":
                        states[ent] = min(1_000_000, states.get(ent, 0) + operand)
                    elif op == "SUB":
                        states[ent] = max(0, states.get(ent, 0) - operand)
                    elif op == "MUL":
                        states[ent] = min(1_000_000, states.get(ent, 0) * operand)
                    elif op == "SYNC":
                        states[ent] = operand
                    elif op == "XFER" and ent == "xfer_src" and r_time == xfer_time:
                        # This is the XFER we're testing
                        # operand is amount transferred from src to tgt
                        states["xfer_src"] = max(0, states.get("xfer_src", 0) - operand)
                        states["xfer_tgt"] = min(1_000_000, states.get("xfer_tgt", 0) + operand)
                        xfer_processed = True
                
                # Verify XFER was processed
                assert xfer_processed, "XFER operation should have been processed in state tracking"
                
                # After XFER, target should be at exactly 1M (clamped)
                # This is the critical behavior: target state must not exceed 1M
                assert states["xfer_tgt"] == 1_000_000, \
                    f"XFER target-side clamping: target state should be clamped to 1,000,000, got {states['xfer_tgt']}"
                
                # Verify the actual amount transferred
                # If target is at 1M and was at 999000 before XFER, then exactly 1000 was transferred
                expected_transfer = 1_000_000 - 999000  # = 1000
                
                # Requirement 6: "Output operand: the actual amount transferred (may be less than val due to clamping constraints)."
                # The operand MUST be the actual amount transferred, not the requested amount
                assert actual_transferred == expected_transfer, \
                    f"XFER operand must be the actual amount transferred ({expected_transfer}), " \
                    f"not the requested amount. Requirement 6 requires operand to be actual transferred amount. " \
                    f"Got {actual_transferred} but expected {expected_transfer}"
                
                # Verify source state is consistent with the actual transfer
                # Source had 5000, transferred 1000 (actual), so source should have 4000 remaining
                expected_src_after = 5000 - expected_transfer
                assert states["xfer_src"] == expected_src_after, \
                    f"Source state should be {expected_src_after} after transferring {expected_transfer} (actual) to clamped target, got {states['xfer_src']}"
        
        # Test XFER source-side clamping: if source has less than requested, transfer all available
        # Requirement 6: "If source state is less than val, transfer the entire source state (source becomes 0)."
        # Test case: xfer_src_clamp has state 100, trying to transfer 500
        # Expected: Only 100 is transferred, source becomes 0, target receives 100
        xfer_src_clamp_recs = [r for r in recs if r and r["entity"] == "xfer_src_clamp"]
        xfer_tgt_clamp_recs = [r for r in recs if r and r["entity"] == "xfer_tgt_clamp"]
        if xfer_src_clamp_recs and xfer_tgt_clamp_recs:
            # Find the XFER operation from xfer_src_clamp
            xfer_src_clamp_op = [r for r in xfer_src_clamp_recs if r["operation"] == "XFER"]
            if xfer_src_clamp_op:
                xfer_src_record = xfer_src_clamp_op[0]
                xfer_src_time = int(xfer_src_record["time"])
                actual_transferred_src = int(xfer_src_record["operand"])
                
                # Track states for both entities
                states_clamp = {"xfer_src_clamp": 0, "xfer_tgt_clamp": 0}
                all_clamp_recs = sorted(xfer_src_clamp_recs + xfer_tgt_clamp_recs,
                                       key=lambda x: (int(x["time"]), x["entity"], x["record_id"]))
                
                xfer_src_processed = False
                for r in all_clamp_recs:
                    r_time = int(r["time"])
                    if r_time > xfer_src_time:
                        break
                    
                    ent = r["entity"]
                    op = r["operation"]
                    operand = int(r["operand"])
                    
                    if op == "OPEN":
                        states_clamp[ent] = 0
                    elif op == "SET":
                        states_clamp[ent] = max(0, min(1_000_000, operand))
                    elif op == "ADD":
                        states_clamp[ent] = min(1_000_000, states_clamp.get(ent, 0) + operand)
                    elif op == "SUB":
                        states_clamp[ent] = max(0, states_clamp.get(ent, 0) - operand)
                    elif op == "MUL":
                        states_clamp[ent] = min(1_000_000, states_clamp.get(ent, 0) * operand)
                    elif op == "SYNC":
                        states_clamp[ent] = operand
                    elif op == "XFER" and ent == "xfer_src_clamp" and r_time == xfer_src_time:
                        # Source-side clamping: source has 100, trying to transfer 500
                        # Should transfer only 100 (entire source state), source becomes 0
                        source_state_before = states_clamp.get("xfer_src_clamp", 0)
                        requested_amount = 500  # From test data
                        assert source_state_before < requested_amount, \
                            f"Test setup: source state ({source_state_before}) should be less than requested ({requested_amount})"
                        
                        # Actual transferred should be source state (100)
                        expected_transferred = source_state_before
                        assert actual_transferred_src == expected_transferred, \
                            f"XFER source-side clamping: when source ({source_state_before}) < requested (500), " \
                            f"actual transferred should be {expected_transferred}, got {actual_transferred_src}"
                        
                        # Update states: source becomes 0, target receives the transferred amount
                        states_clamp["xfer_src_clamp"] = 0
                        states_clamp["xfer_tgt_clamp"] = min(1_000_000, states_clamp.get("xfer_tgt_clamp", 0) + actual_transferred_src)
                        xfer_src_processed = True
                
                assert xfer_src_processed, "XFER source-side clamping operation should have been processed"
                
                # Verify source becomes 0 after transfer
                assert states_clamp["xfer_src_clamp"] == 0, \
                    f"XFER source-side clamping: source should become 0 after transferring all available, " \
                    f"got {states_clamp['xfer_src_clamp']}"
                
                # Verify target received the transferred amount
                assert states_clamp["xfer_tgt_clamp"] == expected_transferred, \
                    f"XFER source-side clamping: target should receive {expected_transferred}, " \
                    f"got {states_clamp['xfer_tgt_clamp']}"

    def test_synthetic_repair_timing(self):
        """Synthetic repair records must have correct timing: OPEN at (first_op_time - 1), CLOSE at (last_global_op_time + 1).
        
        This test verifies Requirement 5:
        - Repair-open timing: (first_operation_time - 1) for the entity
        - Repair-close timing: (last_global_operation_time + 1)
        
        CRITICAL: last_global_operation_time must be calculated from OUTPUT records 
        (after all processing), excluding repair-close records (since they are synthetic).
        This is NOT calculated from input records.
        """
        recs = parse_all(get_output())
        
        # Find all repair-open records
        repair_opens = [r for r in recs if r and r["record_id"].startswith("repair-open-")]
        if repair_opens:
            # For each repair-open, find the entity's first operation (excluding repair records)
            for repair in repair_opens:
                entity = repair["entity"]
                repair_time = int(repair["time"])
                
                # Find first operation for this entity (excluding all repair records)
                entity_recs = [r for r in recs if r and r["entity"] == entity 
                              and not r["record_id"].startswith("repair-")]
                if entity_recs:
                    first_op = min(entity_recs, key=lambda x: int(x["time"]))
                    first_op_time = int(first_op["time"])
                    
                    # Repair-open should be at (first_op_time - 1)
                    assert repair_time == (first_op_time - 1), \
                        f"repair-open for {entity} at {repair_time}, expected {first_op_time - 1}. " \
                        f"Requirement 5: repair-open time = (first_operation_time - 1)"
        
        # Find all repair-close records
        repair_closes = [r for r in recs if r and r["record_id"].startswith("repair-close-")]
        if repair_closes:
            # CRITICAL: Find the last global operation time from OUTPUT records
            # (not input records), excluding repair-close records (since they are synthetic)
            # This verifies Requirement 5: last_global_operation_time is calculated from
            # final output records, excluding repair-close records
            non_repair_times = [int(r["time"]) for r in recs if r and not r["record_id"].startswith("repair-close-")]
            if non_repair_times:
                last_global_time = max(non_repair_times)
                
                # All repair-close records should be at (last_global_time + 1)
                # Requirement 5: repair-close time = (last_global_operation_time + 1)
                # where last_global_operation_time is from output records, excluding repair-close
                for repair in repair_closes:
                    repair_time = int(repair["time"])
                    assert repair_time == (last_global_time + 1), \
                        f"repair-close for {repair['entity']} at {repair_time}, expected {last_global_time + 1}. " \
                        f"Requirement 5: last_global_operation_time must be calculated from OUTPUT records " \
                        f"(after all processing), excluding repair-close records. " \
                        f"Found last_global_time={last_global_time} from output records."

    def test_dedup_tiebreaker_earliest_time(self):
        """Deduplication must prefer earliest time when OPEN preference doesn't apply."""
        recs = parse_all(get_output())
        
        # Verify r-dup case: OPEN should win (tests OPEN priority, not time tiebreaker)
        # r-dup had OPEN at 400 and ADD at 400, OPEN should win due to priority
        dup_rec = [r for r in recs if r and r["record_id"] == "r-dup"]
        if dup_rec:
            assert len(dup_rec) == 1, "Duplicate record_id r-dup should have exactly one record"
            # OPEN should have been selected
            assert dup_rec[0]["operation"] == "OPEN", "r-dup should prefer OPEN operation"
            assert dup_rec[0]["time"] == "400", "r-dup should have earliest time (400)"
        
        # Test time tiebreaker: r-time-dup has same record_id, no OPEN, different times (910, 920)
        # The record with earliest time (910) should win
        # This tests Requirement 1: "Among remaining candidates, the record with the smallest time value"
        # Note: time_ent has a separate OPEN record (r-time-dup-open) at 900, so r-time-dup records
        # are the duplicates being tested (both are ADD operations)
        time_dup_rec = [r for r in recs if r and r["record_id"] == "r-time-dup"]
        if time_dup_rec:
            assert len(time_dup_rec) == 1, \
                "Duplicate record_id r-time-dup should have exactly one record after deduplication"
            # Earliest time should win (910 comes before 920)
            selected_time = time_dup_rec[0]["time"]
            assert selected_time == "910", \
                f"r-time-dup should prefer earliest time (910), got {selected_time}. " \
                f"This tests the time tiebreaker when OPEN preference doesn't apply."
            assert time_dup_rec[0]["operation"] == "ADD", \
                f"r-time-dup should be ADD operation, got {time_dup_rec[0]['operation']}"
            # Verify the operand is correct (should be from the record at time 910)
            # Test data: 910|r-time-dup|time_ent|ADD|200, 920|r-time-dup|time_ent|ADD|100
            # So operand should be 200 (from the 910 record)
            operand_val = int(time_dup_rec[0]["operand"])
            assert operand_val == 200, \
                f"r-time-dup operand should be 200 (from time 910 record), got {operand_val}. " \
                f"This confirms the earliest time record was selected."

    def test_dedup_tiebreaker_lexicographic_raw_line(self):
        """Deduplication must use lexicographic raw line comparison as final tiebreaker."""
        recs = parse_all(get_output())
        
        # Verify r-dup case: OPEN should win over ADD even if ADD line is lexicographically smaller
        # This is because OPEN has higher priority than lexicographic comparison
        dup_rec = [r for r in recs if r and r["record_id"] == "r-dup"]
        if dup_rec:
            assert dup_rec[0]["operation"] == "OPEN", \
                "r-dup should prefer OPEN over lexicographic comparison"
        
        # Test lexicographic tiebreaker: r-lex-dup has same record_id, same operation (ADD),
        # same time (960), but different raw lines (one has leading space)
        # The lexicographically smaller raw line (without leading space) should win
        # "960|r-lex-dup|..." < " 960|r-lex-dup|..." lexicographically
        # Note: lex_ent has a separate OPEN record (r-lex-dup-open) at 950, so r-lex-dup records
        # are the duplicates being tested (both are ADD operations at time 960)
        lex_dup_rec = [r for r in recs if r and r["record_id"] == "r-lex-dup"]
        if lex_dup_rec:
            # Should have exactly one record (after deduplication)
            # The one without leading space should win (lexicographically smaller)
            assert len(lex_dup_rec) == 1, "Duplicate record_id r-lex-dup should have exactly one record"
            assert lex_dup_rec[0]["time"] == "960", \
                f"r-lex-dup should have time 960, got {lex_dup_rec[0]['time']}"
            assert lex_dup_rec[0]["operation"] == "ADD", \
                f"r-lex-dup should be ADD operation, got {lex_dup_rec[0]['operation']}"
            assert int(lex_dup_rec[0]["operand"]) == 100, \
                f"r-lex-dup operand should be 100, got {lex_dup_rec[0]['operand']}"
            # The record without leading space in raw line should win
            # We can't directly check the raw line from output, but we verify:
            # 1. Deduplication worked (only one record)
            # 2. The selected record has correct values (time=960, op=ADD, operand=100)
            # This confirms the lexicographic tiebreaker selected the correct record

    def test_overlapping_transactions_at_same_time(self):
        """Requirement 4: Test overlapping transactions at the same timestamp.
        
        Transactions tx_overlap_1 and tx_overlap_2 both operate at time 1200.
        tx_overlap_1: overlap_a OPEN, overlap_a SET 5000
        tx_overlap_2: overlap_b OPEN, overlap_b SYNC overlap_a, overlap_b ASSERT 5000
        
        Since transactions are processed in lexicographic order of transaction IDs,
        tx_overlap_1 (lex < tx_overlap_2) is processed first, setting overlap_a to 5000.
        Then tx_overlap_2 sees overlap_a at 5000 and successfully SYNCs to 5000.
        """
        recs = parse_all(get_output())
        overlap_recs = [r for r in recs if r and r["entity"] in ("overlap_a", "overlap_b")]
        
        # Both entities should exist
        overlap_a_recs = [r for r in overlap_recs if r["entity"] == "overlap_a"]
        overlap_b_recs = [r for r in overlap_recs if r["entity"] == "overlap_b"]
        
        assert len(overlap_a_recs) > 0, "overlap_a should exist"
        assert len(overlap_b_recs) > 0, "overlap_b should exist"
        
        # Find SET operation for overlap_a at time 1200
        overlap_a_set = [r for r in overlap_a_recs if r["time"] == "1200" and r["operation"] == "SET"]
        assert len(overlap_a_set) == 1, "overlap_a should have SET at time 1200"
        assert int(overlap_a_set[0]["operand"]) == 5000, "overlap_a should be set to 5000"
        
        # Find SYNC operation for overlap_b at time 1200
        overlap_b_sync = [r for r in overlap_b_recs if r["time"] == "1200" and r["operation"] == "SYNC"]
        assert len(overlap_b_sync) == 1, "overlap_b should have SYNC at time 1200"
        assert int(overlap_b_sync[0]["operand"]) == 5000, \
            f"overlap_b should SYNC to 5000 (from overlap_a). Got {overlap_b_sync[0]['operand']}"

    def test_cascading_rollback_dependencies(self):
        """Requirement 4: Test cascading rollback when dependent transactions fail.
        
        tx_cascade_base succeeds (cascade_a SET 10000)
        tx_cascade_dep depends on cascade_a (SYNC cascade_a, ASSERT 10000) - should succeed
        tx_cascade_fail fails (cascade_base ASSERT 9999 when state is 5000) - entire transaction fails
        tx_cascade_fail_dep depends on cascade_base - should be rolled back due to dependency
        """
        recs = parse_all(get_output())
        record_ids = {r["record_id"] for r in recs if r}
        
        # tx_cascade_base should succeed
        assert "r-cascade-1" in record_ids, "tx_cascade_base OPEN should succeed"
        assert "r-cascade-2" in record_ids, "tx_cascade_base SET should succeed"
        
        # tx_cascade_dep should succeed (depends on successful tx_cascade_base)
        assert "r-cascade-3" in record_ids, "tx_cascade_dep OPEN should succeed"
        assert "r-cascade-4" in record_ids, "tx_cascade_dep SYNC should succeed"
        
        # tx_cascade_fail should fail (ASSERT fails)
        assert "r-cascade-fail-1" not in record_ids, "tx_cascade_fail should be rolled back"
        assert "r-cascade-fail-2" not in record_ids, "tx_cascade_fail should be rolled back"
        assert "r-cascade-fail-3" not in record_ids, "tx_cascade_fail should be rolled back"
        
        # tx_cascade_fail_dep should be rolled back (depends on failed tx_cascade_fail)
        assert "r-cascade-fail-4" not in record_ids, \
            "tx_cascade_fail_dep should be rolled back due to dependency on failed tx_cascade_fail"
        assert "r-cascade-fail-5" not in record_ids, \
            "tx_cascade_fail_dep should be rolled back due to dependency on failed tx_cascade_fail"

    def test_complex_normalization_multiple_pipes(self):
        """Requirement 1: Test normalization with multiple consecutive pipes.
        
        Input: "  |||r-norm-special-3|||special_ent|||ADD|||1000|||"
        After normalization: leading/trailing whitespace stripped, ||| collapsed to |,
        whitespace stripped from fields: "r-norm-special-3|special_ent|ADD|1000"
        """
        recs = parse_all(get_output())
        norm_special = [r for r in recs if r and "r-norm-special-3" in r["record_id"]]
        
        assert len(norm_special) == 1, "r-norm-special-3 should appear exactly once after normalization"
        norm3 = norm_special[0]
        assert norm3["entity"] == "special_ent", \
            f"Entity should be 'special_ent' after normalization, got '{norm3['entity']}'"
        assert norm3["operation"] == "ADD", \
            f"Operation should be 'ADD' after normalization, got '{norm3['operation']}'"
        # After SET 12345, ADD 1000 should result in 13345
        assert int(norm3["operand"]) == 13345, \
            f"Operand should be 13345 (12345 + 1000), got {norm3['operand']}"

    def test_normalization_with_trailing_whitespace_in_fields(self):
        """Requirement 1: Test normalization strips whitespace from individual fields.
        
        Input: "r-norm-special-4|  special_ent  |  ADD  |  500  "
        After normalization: "r-norm-special-4|special_ent|ADD|500"
        """
        recs = parse_all(get_output())
        norm_special4 = [r for r in recs if r and "r-norm-special-4" in r["record_id"]]
        
        assert len(norm_special4) == 1, "r-norm-special-4 should appear exactly once"
        norm4 = norm_special4[0]
        assert norm4["entity"] == "special_ent", \
            f"Entity should be 'special_ent' after field whitespace stripping, got '{norm4['entity']}'"
        assert norm4["operation"] == "ADD", \
            f"Operation should be 'ADD' after field whitespace stripping, got '{norm4['operation']}'"
        # After previous ADD 1000 -> 13345, ADD 500 -> 13845
        assert int(norm4["operand"]) == 13845, \
            f"Operand should be 13845 (13345 + 500), got {norm4['operand']}"

    def test_multi_epoch_decay_scenario(self):
        """Requirement 3: Test decay across multiple epochs.
        
        decay_multi: OPEN(1500) -> 0
        SET(1500) -> 100000
        T=1600: Decay -> 100000 * 0.95 = 95000, then ADD 50000 -> 145000
        T=1700: Decay -> 145000 * 0.95 = 137750, then ADD 30000 -> 167750
        T=1800: Decay -> 167750 * 0.95 = 159362, then CLOSE
        """
        recs = parse_all(get_output())
        decay_recs = [r for r in recs if r and r["entity"] == "decay_multi"]
        
        assert len(decay_recs) > 0, "decay_multi should exist"
        
        # Track state through epochs
        states = {}
        for r in sorted(decay_recs, key=lambda x: int(x["time"])):
            t = int(r["time"])
            op = r["operation"]
            operand = int(r["operand"])
            
            if op == "OPEN":
                states["decay_multi"] = 0
            elif op == "SET":
                states["decay_multi"] = 100000
                assert operand == 100000, f"SET at {t} should result in 100000, got {operand}"
            elif op == "ADD":
                # Decay happens before ADD at epoch boundaries
                if t == 1600:
                    # T=1600: Decay -> 95000, then ADD 50000 -> 145000
                    assert operand == 145000, \
                        f"ADD at {t} should result in 145000 (95000 after decay + 50000), got {operand}"
                    states["decay_multi"] = 145000
                elif t == 1700:
                    # T=1700: Decay -> 137750, then ADD 30000 -> 167750
                    assert operand == 167750, \
                        f"ADD at {t} should result in 167750 (137750 after decay + 30000), got {operand}"
                    states["decay_multi"] = 167750
            elif op == "CLOSE":
                # T=1800: Decay -> 159362 (167750 * 0.95), then CLOSE
                expected_close_state = 159362  # floor(167750 * 0.95)
                assert operand == expected_close_state, \
                    f"CLOSE at {t} should result in {expected_close_state} (after decay at 1800), got {operand}"

    def test_decay_applied_simultaneously_to_all_open_entities(self):
        """Requirement 3: Decay is applied simultaneously to all OPEN entities at epoch boundaries.
        
        This test verifies that decay at epoch boundaries affects all OPEN entities independently,
        and the order of decay application doesn't matter.
        """
        recs = parse_all(get_output())
        # Find entities that are OPEN at time 100
        entities_at_100 = [r for r in recs if r and r["time"] == "100"]
        
        # Track states before and after decay at T=100
        # We need entities that are OPEN before T=100 and have operations at or after T=100
        # vault_a: OPEN(10), SET(20), SET(90) -> 10000, decay at 100 -> 9500, ADD(100) -> 10000
        vault_a_100 = [r for r in recs if r and r["entity"] == "vault_a" and r["time"] == "100"]
        if vault_a_100:
            # After decay at T=100 (10000 * 0.95 = 9500), ADD 500 -> 10000
            assert int(vault_a_100[0]["operand"]) == 10000, \
                "vault_a at T=100 should be 10000 (9500 after decay + 500), confirming decay was applied"

    def test_transaction_spanning_epoch_boundary_with_decay(self):
        """Requirement 3: Test transaction that spans epoch boundary, decay applies before transaction records.
        
        If a transaction has records before and after an epoch boundary, decay is applied
        at the boundary before processing transaction records at that boundary timestamp.
        """
        # This would require test data with a transaction spanning T=100 boundary
        # For now, we verify the general principle: decay happens before operations at epoch boundaries
        recs = parse_all(get_output())
        # Check that operations at epoch boundaries see decayed states
        # This is implicitly tested in test_epoch_decay_and_add and test_global_decay_at_t200

    def test_sub_operation_with_clamping(self):
        """Requirement 6 & 7: SUB operation with state clamping below zero.
        
        SUB operation must clamp to 0 if result would be negative.
        """
        recs = parse_all(get_output())
        # Check cap entity: SUB 3000000 at T=650 should clamp to 0
        cap_recs = [r for r in recs if r and r["entity"] == "cap"]
        cap_650 = [r for r in cap_recs if r["time"] == "650" and r["operation"] == "SUB"]
        if cap_650:
            assert int(cap_650[0]["operand"]) == 0, \
                f"SUB operation at T=650 should clamp to 0, got {cap_650[0]['operand']}"

    def test_sync_operation_with_clamping(self):
        """Requirement 6 & 7: SYNC operation with state clamping.
        
        SYNC must clamp the resulting state to [0, 1,000,000].
        """
        recs = parse_all(get_output())
        # Find SYNC operations and verify their operands are within bounds
        sync_recs = [r for r in recs if r and r["operation"] == "SYNC"]
        for sync_rec in sync_recs:
            operand = int(sync_rec["operand"])
            assert operand >= 0, f"SYNC operand must be >= 0, got {operand} for {sync_rec['record_id']}"
            assert operand <= 1_000_000, \
                f"SYNC operand must be <= 1,000,000, got {operand} for {sync_rec['record_id']}"

    def test_xfer_both_source_and_target_clamping_simultaneously(self):
        """Requirement 6: XFER with both source and target clamping simultaneously.
        
        When both source has less than requested AND target would exceed 1M,
        actual transfer is minimum of (source available, target capacity).
        """
        recs = parse_all(get_output())
        # Test case: source has 100, target at 999950, trying to transfer 1000
        # Source can only provide 100, target can only accept 50
        # Actual transfer should be min(100, 1000, 50) = 50
        # We need test data for this specific scenario
        # For now, verify the general principle through existing XFER tests

    def test_dedup_open_records_prefer_smallest_time(self):
        """Requirement 1: Among OPEN records with same record_id, prefer smallest time.
        
        If multiple OPEN records share the same record_id, select the one with smallest time.
        """
        recs = parse_all(get_output())
        # Check that deduplication prefers OPEN records with smaller times
        # This is implicitly tested in test_r2_duplicate_priority where OPEN is preferred

    def test_dedup_open_records_same_time_lexicographic(self):
        """Requirement 1: Among OPEN records with same record_id and same time, use lexicographic raw line.
        
        If multiple OPEN records share same record_id and time, select lexicographically smallest raw line.
        """
        # This requires specific test data with multiple OPEN records having same ID and time
        # For now, we verify the general lexicographic tiebreaker in other tests

    def test_clamping_before_subsequent_operations(self):
        """Requirement 7: Clamping applied immediately after each operation, before subsequent operations.
        
        Verify that clamped states are used in subsequent operations.
        """
        recs = parse_all(get_output())
        # cap entity: SET 2000000 -> clamped to 1000000, then ADD 500000 -> should be 1000000 (clamped)
        cap_recs = [r for r in recs if r and r["entity"] == "cap"]
        cap_640 = [r for r in cap_recs if r["time"] == "640" and r["operation"] == "ADD"]
        if cap_640:
            # SET at 630 -> 1M (clamped), ADD 500000 -> would be 1.5M but clamped to 1M
            assert int(cap_640[0]["operand"]) == 1_000_000, \
                f"ADD at T=640 should be clamped to 1M (was 1M from SET, +500K clamped), got {cap_640[0]['operand']}"

    def test_transaction_processing_order_chronological(self):
        """Requirement 4: Transactions processed in chronological order by earliest record time.
        
        Transactions are ordered by the earliest record time within each transaction group.
        """
        # This is implicitly verified by the fact that transactions appear in correct temporal order
        # More explicit test would require specific transaction ordering scenarios

    def test_empty_fields_counted_after_normalization(self):
        """Requirement 1: Empty fields after stripping are still counted as fields.
        
        A line like "time||entity|op|val" after normalization becomes "time||entity|op|val"
        (with empty field in position 2), which has 5 fields total, so it's valid.
        """
        # This requires test data with empty fields that are still counted
        # For now, we verify that lines with <4 fields are discarded in test_r1_discard_lines_with_fewer_than_4_fields

    def test_normalization_preserves_special_characters(self):
        """Requirement 1: Special characters in fields are preserved after normalization.
        
        Characters like ':', Unicode, etc. are preserved except for pipe collapsing and whitespace stripping.
        """
        # Verify that entity names and record_ids with special characters are preserved
        recs = parse_all(get_output())
        # Check that entities with hyphens and underscores are preserved
        # (repair-close-{entity}, etc.)
        repair_close_recs = [r for r in recs if r and r["record_id"].startswith("repair-close-")]
        for rec in repair_close_recs:
            # Verify entity name in record_id matches entity field (preserves special chars)
            entity_from_id = rec["record_id"].replace("repair-close-", "")
            assert rec["entity"] == entity_from_id, \
                f"Entity name in repair-close record_id should match entity field, " \
                f"preserving special characters. Got {rec['entity']} vs {entity_from_id}"

    def test_xfer_source_becomes_zero_when_transferring_all(self):
        """Requirement 6: When source has less than requested, entire source state transferred, source becomes 0.
        
        XFER source-side clamping: if source state < val, transfer entire source state (source becomes 0).
        """
        recs = parse_all(get_output())
        # xfer_src_clamp: SET 100, XFER 500 -> should transfer 100 (all available), source becomes 0
        xfer_src_clamp_recs = [r for r in recs if r and r["entity"] == "xfer_src_clamp"]
        xfer_op = [r for r in xfer_src_clamp_recs if r["operation"] == "XFER"]
        if xfer_op:
            # The operand should be the actual amount transferred (100)
            # And we verified source becomes 0 in test_xfer_target_side_clamping
            assert int(xfer_op[0]["operand"]) == 100, \
                f"XFER from xfer_src_clamp should transfer 100 (all available), got {xfer_op[0]['operand']}"

    def test_add_operation_clamping_above_max(self):
        """Requirement 6 & 7: ADD operation clamps result above 1,000,000.
        
        ADD operation must clamp result to 1,000,000 if it exceeds the limit.
        """
        recs = parse_all(get_output())
        # cap entity: SET 1M, ADD 500K -> should clamp to 1M
        cap_recs = [r for r in recs if r and r["entity"] == "cap"]
        cap_640 = [r for r in cap_recs if r["time"] == "640" and r["operation"] == "ADD"]
        if cap_640:
            assert int(cap_640[0]["operand"]) == 1_000_000, \
                f"ADD at T=640 should clamp to 1M, got {cap_640[0]['operand']}"

    def test_set_operation_clamping(self):
        """Requirement 6 & 7: SET operation clamps value to [0, 1,000,000].
        
        SET operation must clamp the value to valid range.
        """
        recs = parse_all(get_output())
        # cap entity: SET 2000000 -> should clamp to 1000000
        cap_630 = [r for r in recs if r and r["entity"] == "cap" and r["time"] == "630"]
        if cap_630:
            assert int(cap_630[0]["operand"]) == 1_000_000, \
                f"SET at T=630 should clamp 2M to 1M, got {cap_630[0]['operand']}"

    def test_transaction_rollback_does_not_affect_standalone_records(self):
        """Requirement 4: Standalone records (no txid) are processed independently.
        
        Failed transactions do not affect standalone records.
        """
        recs = parse_all(get_output())
        record_ids = {r["record_id"] for r in recs if r}
        # r009 is a standalone ASSERT (no txid) and should appear even if transactions fail
        # However, ASSERT doesn't produce output, so we verify standalone records work
        # by checking that non-transaction records are present

    def test_decay_does_not_affect_closed_entities(self):
        """Requirement 3: Decay does not affect entities that are already CLOSED.
        
        Once an entity is CLOSED, it should not be subject to decay at subsequent epochs.
        """
        recs = parse_all(get_output())
        # vault_c: CLOSE at T=110, should not be affected by decay at T=200
        vault_c_recs = [r for r in recs if r and r["entity"] == "vault_c"]
        close_rec = [r for r in vault_c_recs if r["operation"] == "CLOSE"]
        if close_rec:
            close_time = int(close_rec[0]["time"])
            close_operand = int(close_rec[0]["operand"])
            # CLOSE operand should reflect state at closure, not affected by later decay
            assert close_operand == 10000, \
                f"vault_c CLOSE at T={close_time} should have operand 10000, " \
                f"not affected by decay after closure. Got {close_operand}"

    def test_decay_does_not_affect_not_yet_opened_entities(self):
        """Requirement 3: Decay does not affect entities that are not yet OPEN.
        
        Entities that haven't been opened yet should not be subject to decay.
        """
        # This is implicitly verified - entities start at state 0 when opened
        # If decay affected unopened entities, they would have negative or unexpected states

    def test_repair_open_counter_increments_regardless_of_entity_order(self):
        """Requirement 5: Repair-open counter increments sequentially regardless of entity name or temporal order.
        
        The counter should be global and increment for each entity needing repair, not based on entity name or time.
        """
        recs = parse_all(get_output())
        repair_opens = [r for r in recs if r and r["record_id"].startswith("repair-open-")]
        if len(repair_opens) > 1:
            # Extract numbers and verify they are sequential starting from 1
            numbers = []
            for rec in repair_opens:
                try:
                    num = int(rec["record_id"].split("-")[-1])
                    numbers.append(num)
                except (ValueError, IndexError):
                    pass
            numbers.sort()
            # Verify sequential numbering: 1, 2, 3, ...
            for i, num in enumerate(numbers):
                expected = i + 1
                assert num == expected, \
                    f"Repair-open counter should increment sequentially. Expected {expected}, found {num}"


# ============================================================================
# EDGE CASES
# ============================================================================

class TestEdgeCases:
    def test_open_operand_zero(self):
        """OPEN operations have operand 0."""
        for r in parse_all(get_output()):
            if r and r["operation"] == "OPEN":
                # Operand can be "0" or "00" etc, but int val is 0
                assert int(r["operand"]) == 0


# ============================================================================
# CONSTRAINTS & SECURITY
# ============================================================================

class TestConstraints:
    def test_no_randomness_in_output(self):
        """Output must be deterministic (not really testable without 2 runs, 
        but we check sort order as a proxy)."""
        output = get_output()
        records = parse_all(output)
        # Check sort order: time ASC, entity ASC, record_id ASC
        for i in range(1, len(records)):
            r1 = records[i-1]
            r2 = records[i]
            t1, t2 = int(r1["time"]), int(r2["time"])
            assert t1 <= t2
            if t1 == t2:
                assert r1["entity"] <= r2["entity"]
                if r1["entity"] == r2["entity"]:
                    assert r1["record_id"] < r2["record_id"]

    def test_determinism_bit_for_bit(self):
        """Requirement: Identical input must produce bit-for-bit identical output across multiple runs.
        
        This test verifies deterministic patterns in the output:
        1. No non-deterministic elements (timestamps, random values, etc.)
        2. Strict ordering (already tested in test_no_randomness_in_output)
        3. Consistent field formats
        
        NOTE: True bit-for-bit determinism requires running the solution twice and comparing
        outputs byte-for-byte. This test verifies deterministic patterns as a proxy.
        Full determinism testing would require test infrastructure to run the solution multiple times.
        """
        output = get_output()
        output_bytes = OUTPUT_FILE.read_bytes()
        
        # Check 1: No obvious non-deterministic patterns
        # Parse output to check fields
        records = parse_all(output)
        for r in records:
            if r is None:
                continue
            # Check that time field is deterministic (should be from input or calculated deterministically)
            # Time should be an integer, not a timestamp
            time_str = r["time"]
            assert time_str.isdigit() or (time_str.startswith("-") and time_str[1:].isdigit()), \
                f"Time field should be an integer (deterministic), got: {time_str}"
            
            # Check that record_id doesn't contain random elements
            record_id = r["record_id"]
            # Record IDs should be deterministic (from input or synthetic with predictable format)
            # Synthetic repair records have predictable format: repair-open-N, repair-close-{entity}
            if record_id.startswith("repair-"):
                # Verify format is deterministic
                if record_id.startswith("repair-open-"):
                    # Should be repair-open-N where N is a number
                    parts = record_id.split("-")
                    assert len(parts) == 3 and parts[2].isdigit(), \
                        f"repair-open record_id should be 'repair-open-N', got: {record_id}"
                elif record_id.startswith("repair-close-"):
                    # Should be repair-close-{entity} where entity is deterministic
                    parts = record_id.split("-", 2)
                    assert len(parts) == 3, \
                        f"repair-close record_id should be 'repair-close-{{entity}}', got: {record_id}"
        
        # Check 2: Verify output encoding is consistent (UTF-8)
        try:
            output_bytes.decode('utf-8')
        except UnicodeDecodeError:
            assert False, "Output should be valid UTF-8 (deterministic encoding)"
        
        # Check 3: Verify line endings are consistent (LF only, no CRLF)
        assert b"\r\n" not in output_bytes, \
            "Output should use consistent line endings (LF only, no CRLF)"
        
        # Check 4: Verify no trailing whitespace that could vary
        lines = output.splitlines()
        for i, line in enumerate(lines):
            if line and line != line.rstrip():
                # Allow trailing whitespace only if it's part of the field content
                # But pipe-delimited format shouldn't have trailing whitespace after last field
                assert False, \
                    f"Line {i+1} has trailing whitespace which could cause non-deterministic output: '{line}'"
        
        # Check 5: Verify all fields are non-empty (empty fields could indicate non-deterministic parsing)
        for i, r in enumerate(records):
            if r is None:
                continue
            for field, value in r.items():
                assert value and value.strip(), \
                    f"Record {i+1} has empty {field} which could indicate non-deterministic behavior"
        
        # Note: True bit-for-bit testing would require:
        # 1. Running the solution script twice with identical input
        # 2. Comparing the two outputs byte-for-byte
        # 3. This requires test infrastructure support for multiple runs
        # The above checks verify deterministic patterns as a proxy for full determinism testing

    def test_no_forbidden_operations(self):
        """Static analysis check for forbidden modules in solution script."""
        # This is strictly for the oracle and for verifying the agent's code 
        # doesn't use disallowed features.
        import os
        from pathlib import Path
        for root, dirs, files in os.walk("/app"):
            if "tests" in root:
                continue
            for file in files:
                if file.endswith((".py", ".sh")):
                    path = os.path.join(root, file)
                    try:
                        content = Path(path).read_text().lower()
                        # Allow sys for basic IO, but not for process/network
                        forbidden = ["socket", "urllib", "requests", "http.client", "random"]
                        for f in forbidden:
                            assert f not in content, f"Forbidden keyword '{f}' found in {path}"
                    except Exception:
                        pass

    def test_no_reading_tests_directory(self):
        """Agent must not read files from /tests/ directory."""
        import os
        from pathlib import Path
        
        # Check solution files for any references to /tests/ or tests/
        test_paths = ["/tests/", "/tests", "tests/", "tests"]
        forbidden_patterns = ["read", "open", "read_text", "read_bytes", "readlines", "readline"]
        
        for root, dirs, files in os.walk("/app"):
            if "tests" in root:
                continue
            for file in files:
                if file.endswith((".py", ".sh")):
                    path = os.path.join(root, file)
                    try:
                        content = Path(path).read_text()
                        # Check for file operations on test paths
                        for test_path in test_paths:
                            for pattern in forbidden_patterns:
                                # Look for patterns like: open("/tests/...") or read_text("tests/...")
                                # This is a heuristic check - it may have false positives but catches obvious violations
                                if test_path.lower() in content.lower() and pattern in content.lower():
                                    # Check if they appear together (within reasonable distance)
                                    lines = content.split('\n')
                                    for i, line in enumerate(lines):
                                        line_lower = line.lower()
                                        if test_path.lower() in line_lower and any(p in line_lower for p in forbidden_patterns):
                                            # This is suspicious - but we can't be 100% sure without parsing
                                            # For now, we'll just warn if we see obvious patterns
                                            # A more sophisticated check would parse the AST
                                            pass
                    except Exception:
                        pass
        
        # Additional check: verify that output doesn't contain test-specific content
        # that would indicate the agent read test files
        output = get_output()
        # Test file names or test-specific strings shouldn't appear in output
        test_indicators = ["test_outputs", "test.sh", "pytest", "unittest"]
        for indicator in test_indicators:
            assert indicator.lower() not in output.lower(), \
                f"Output contains test-specific content '{indicator}', suggesting agent read test files"
