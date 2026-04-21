#!/bin/bash
# Generate comprehensive test event files for crash-ledger task
# 4x complexity: More files, complex patterns, edge cases, stress scenarios

set -e

EVENTS_DIR="/data/events"
mkdir -p "${EVENTS_DIR}"

echo "Generating complex test event files (4x complexity)..."

# ============================================================================
# File 1: Basic credits and debits (foundation)
# ============================================================================
cat > "${EVENTS_DIR}/events1.ndjson" << 'EOF'
{"event_id": "evt-001", "op": "credit", "account": "alice", "amount": 100}
{"event_id": "evt-002", "op": "credit", "account": "bob", "amount": 50}
{"event_id": "evt-003", "op": "debit", "account": "alice", "amount": 30}
{"event_id": "evt-004", "op": "credit", "account": "charlie", "amount": 200}
EOF

# ============================================================================
# File 2: Duplicate events across files (idempotency test)
# ============================================================================
cat > "${EVENTS_DIR}/events2.ndjson" << 'EOF'
{"event_id": "evt-001", "op": "credit", "account": "alice", "amount": 100}
{"event_id": "evt-005", "op": "debit", "account": "bob", "amount": 20}
{"event_id": "evt-006", "op": "credit", "account": "dave", "amount": 75}
{"event_id": "evt-003", "op": "debit", "account": "alice", "amount": 30}
{"event_id": "evt-007", "op": "credit", "account": "eve", "amount": 150}
EOF

# ============================================================================
# File 3: Complex multi-account transactions
# ============================================================================
cat > "${EVENTS_DIR}/events3.ndjson" << 'EOF'
{"event_id": "evt-008", "op": "credit", "account": "alice", "amount": 50}
{"event_id": "evt-009", "op": "debit", "account": "charlie", "amount": 100}
{"event_id": "evt-010", "op": "credit", "account": "eve", "amount": 150}
{"event_id": "evt-011", "op": "debit", "account": "alice", "amount": 25}
{"event_id": "evt-012", "op": "credit", "account": "frank", "amount": 80}
{"event_id": "evt-013", "op": "debit", "account": "frank", "amount": 40}
{"event_id": "evt-014", "op": "credit", "account": "grace", "amount": 90}
EOF

# ============================================================================
# File 4: Large amounts and boundary cases
# ============================================================================
cat > "${EVENTS_DIR}/events4.ndjson" << 'EOF'
{"event_id": "evt-015", "op": "credit", "account": "henry", "amount": 1000}
{"event_id": "evt-016", "op": "debit", "account": "henry", "amount": 500}
{"event_id": "evt-017", "op": "credit", "account": "iris", "amount": 2000}
{"event_id": "evt-018", "op": "debit", "account": "jack", "amount": 750}
{"event_id": "evt-019", "op": "credit", "account": "jack", "amount": 2000}
{"event_id": "evt-020", "op": "debit", "account": "jack", "amount": 500}
{"event_id": "evt-021", "op": "credit", "account": "kate", "amount": 3000}
{"event_id": "evt-022", "op": "debit", "account": "kate", "amount": 1500}
EOF

# ============================================================================
# File 5: Many small transactions (stress test)
# ============================================================================
cat > "${EVENTS_DIR}/events5.ndjson" << 'EOF'
{"event_id": "evt-023", "op": "credit", "account": "lisa", "amount": 1}
{"event_id": "evt-024", "op": "credit", "account": "lisa", "amount": 2}
{"event_id": "evt-025", "op": "credit", "account": "lisa", "amount": 3}
{"event_id": "evt-026", "op": "credit", "account": "lisa", "amount": 4}
{"event_id": "evt-027", "op": "credit", "account": "lisa", "amount": 5}
{"event_id": "evt-028", "op": "debit", "account": "lisa", "amount": 3}
{"event_id": "evt-029", "op": "debit", "account": "lisa", "amount": 2}
{"event_id": "evt-030", "op": "credit", "account": "mike", "amount": 10}
{"event_id": "evt-031", "op": "credit", "account": "mike", "amount": 20}
{"event_id": "evt-032", "op": "debit", "account": "mike", "amount": 15}
{"event_id": "evt-033", "op": "credit", "account": "nina", "amount": 7}
{"event_id": "evt-034", "op": "debit", "account": "nina", "amount": 3}
{"event_id": "evt-035", "op": "credit", "account": "nina", "amount": 8}
EOF

# ============================================================================
# File 6: Complex duplicate patterns (same event_id in multiple files)
# ============================================================================
cat > "${EVENTS_DIR}/events6.ndjson" << 'EOF'
{"event_id": "evt-001", "op": "credit", "account": "alice", "amount": 100}
{"event_id": "evt-003", "op": "debit", "account": "alice", "amount": 30}
{"event_id": "evt-036", "op": "credit", "account": "oscar", "amount": 250}
{"event_id": "evt-037", "op": "debit", "account": "oscar", "amount": 100}
{"event_id": "evt-038", "op": "credit", "account": "patricia", "amount": 180}
{"event_id": "evt-039", "op": "debit", "account": "patricia", "amount": 60}
{"event_id": "evt-040", "op": "credit", "account": "quinn", "amount": 320}
EOF

# ============================================================================
# File 7: Negative balance scenarios (debits exceed credits)
# ============================================================================
cat > "${EVENTS_DIR}/events7.ndjson" << 'EOF'
{"event_id": "evt-041", "op": "debit", "account": "robert", "amount": 100}
{"event_id": "evt-042", "op": "credit", "account": "robert", "amount": 50}
{"event_id": "evt-043", "op": "debit", "account": "sarah", "amount": 200}
{"event_id": "evt-044", "op": "credit", "account": "sarah", "amount": 150}
{"event_id": "evt-045", "op": "debit", "account": "sarah", "amount": 100}
{"event_id": "evt-046", "op": "credit", "account": "thomas", "amount": 75}
{"event_id": "evt-047", "op": "debit", "account": "thomas", "amount": 200}
EOF

# ============================================================================
# File 8: Rapid alternating credits/debits (ordering test)
# ============================================================================
cat > "${EVENTS_DIR}/events8.ndjson" << 'EOF'
{"event_id": "evt-048", "op": "credit", "account": "ursula", "amount": 100}
{"event_id": "evt-049", "op": "debit", "account": "ursula", "amount": 50}
{"event_id": "evt-050", "op": "credit", "account": "ursula", "amount": 75}
{"event_id": "evt-051", "op": "debit", "account": "ursula", "amount": 25}
{"event_id": "evt-052", "op": "credit", "account": "ursula", "amount": 200}
{"event_id": "evt-053", "op": "debit", "account": "ursula", "amount": 100}
{"event_id": "evt-054", "op": "credit", "account": "victor", "amount": 300}
{"event_id": "evt-055", "op": "debit", "account": "victor", "amount": 150}
{"event_id": "evt-056", "op": "credit", "account": "victor", "amount": 50}
EOF

# ============================================================================
# File 9: Empty file (edge case)
# ============================================================================
touch "${EVENTS_DIR}/empty.ndjson"

# ============================================================================
# File 10: File with invalid JSON mixed with valid (corruption test)
# ============================================================================
cat > "${EVENTS_DIR}/invalid.ndjson" << 'EOF'
{"event_id": "evt-057", "op": "credit", "account": "wendy", "amount": 120}
not valid json line should be skipped
{"event_id": "evt-058", "op": "debit", "account": "wendy", "amount": 40}
{"invalid": "json" missing required fields
{"event_id": "evt-059", "op": "credit", "account": "xavier", "amount": 90}
{"event_id": "evt-060", "op": "debit", "account": "xavier", "amount": 30}
malformed json {event_id: "evt-061"
{"event_id": "evt-062", "op": "credit", "account": "yolanda", "amount": 110}
EOF

# ============================================================================
# File 11: File with missing fields (incomplete events)
# ============================================================================
cat > "${EVENTS_DIR}/incomplete.ndjson" << 'EOF'
{"event_id": "evt-063", "op": "credit", "account": "zachary"}
{"event_id": "evt-064", "op": "debit", "account": "zachary", "amount": 30}
{"event_id": "evt-065", "op": "credit", "account": "zachary", "amount": 60}
{"event_id": "evt-066", "account": "alice", "amount": 50}
{"event_id": "evt-067", "op": "credit", "amount": 70}
{"event_id": "evt-068", "op": "credit", "account": "bob", "amount": 80}
EOF

# ============================================================================
# File 12: Very long account names and event IDs (edge cases)
# ============================================================================
cat > "${EVENTS_DIR}/long_names.ndjson" << 'EOF'
{"event_id": "evt-069-very-long-event-id-with-many-characters-to-test-parsing", "op": "credit", "account": "account-with-very-long-name-that-might-cause-issues", "amount": 100}
{"event_id": "evt-069-debit-very-long-event-id-with-many-characters-to-test-parsing-debit", "op": "debit", "account": "account-with-very-long-name-that-might-cause-issues", "amount": 50}
{"event_id": "evt-070", "op": "debit", "account": "another-very-long-account-name-for-testing-purposes", "amount": 50}
{"event_id": "evt-071", "op": "credit", "account": "short", "amount": 200}
{"event_id": "evt-072-abcdefghijklmnopqrstuvwxyz0123456789", "op": "debit", "account": "account123456789", "amount": 75}
EOF

# ============================================================================
# File 13: Same account, many transactions (consolidation test)
# ============================================================================
cat > "${EVENTS_DIR}/consolidation.ndjson" << 'EOF'
{"event_id": "evt-073", "op": "credit", "account": "consolidated", "amount": 10}
{"event_id": "evt-074", "op": "credit", "account": "consolidated", "amount": 20}
{"event_id": "evt-075", "op": "credit", "account": "consolidated", "amount": 30}
{"event_id": "evt-076", "op": "credit", "account": "consolidated", "amount": 40}
{"event_id": "evt-077", "op": "debit", "account": "consolidated", "amount": 25}
{"event_id": "evt-078", "op": "debit", "account": "consolidated", "amount": 35}
{"event_id": "evt-079", "op": "credit", "account": "consolidated", "amount": 50}
{"event_id": "evt-080", "op": "debit", "account": "consolidated", "amount": 15}
EOF

# ============================================================================
# File 14: Maximum complexity - all patterns combined
# ============================================================================
cat > "${EVENTS_DIR}/complex.ndjson" << 'EOF'
{"event_id": "evt-081", "op": "credit", "account": "complex1", "amount": 1000}
{"event_id": "evt-082", "op": "debit", "account": "complex1", "amount": 250}
{"event_id": "evt-083", "op": "credit", "account": "complex1", "amount": 500}
{"event_id": "evt-084", "op": "debit", "account": "complex1", "amount": 300}
{"event_id": "evt-085", "op": "credit", "account": "complex2", "amount": 2000}
{"event_id": "evt-086", "op": "debit", "account": "complex2", "amount": 800}
{"event_id": "evt-087", "op": "credit", "account": "complex2", "amount": 400}
{"event_id": "evt-088", "op": "debit", "account": "complex2", "amount": 600}
{"event_id": "evt-089", "op": "credit", "account": "complex3", "amount": 150}
{"event_id": "evt-090", "op": "debit", "account": "complex3", "amount": 75}
{"event_id": "evt-091", "op": "credit", "account": "complex3", "amount": 200}
{"event_id": "evt-092", "op": "debit", "account": "complex3", "amount": 100}
{"event_id": "evt-093", "op": "credit", "account": "complex4", "amount": 50}
{"event_id": "evt-094", "op": "debit", "account": "complex4", "amount": 25}
{"event_id": "evt-095", "op": "credit", "account": "complex4", "amount": 75}
{"event_id": "evt-096", "op": "debit", "account": "complex4", "amount": 50}
EOF

# ============================================================================
# File 15: Stress test - many accounts with single transactions
# ============================================================================
for i in {097..150}; do
    account_num=$((i - 96))
    echo "{\"event_id\": \"evt-$i\", \"op\": \"credit\", \"account\": \"stress$account_num\", \"amount\": $((account_num * 10))}" >> "${EVENTS_DIR}/stress.ndjson"
done

# ============================================================================
# File 16: Duplicate stress - same events repeated many times
# ============================================================================
cat > "${EVENTS_DIR}/duplicate_stress.ndjson" << 'EOF'
{"event_id": "evt-dup-001", "op": "credit", "account": "duplicate_test", "amount": 100}
{"event_id": "evt-dup-001", "op": "credit", "account": "duplicate_test", "amount": 100}
{"event_id": "evt-dup-001", "op": "credit", "account": "duplicate_test", "amount": 100}
{"event_id": "evt-dup-002", "op": "debit", "account": "duplicate_test", "amount": 50}
{"event_id": "evt-dup-002", "op": "debit", "account": "duplicate_test", "amount": 50}
{"event_id": "evt-dup-003", "op": "credit", "account": "duplicate_test2", "amount": 200}
{"event_id": "evt-dup-003", "op": "credit", "account": "duplicate_test2", "amount": 200}
{"event_id": "evt-dup-004", "op": "debit", "account": "duplicate_test2", "amount": 100}
{"event_id": "evt-dup-004", "op": "debit", "account": "duplicate_test2", "amount": 100}
{"event_id": "evt-dup-004", "op": "debit", "account": "duplicate_test2", "amount": 100}
EOF

# ============================================================================
# File 17: Boundary values - minimum and maximum amounts
# ============================================================================
cat > "${EVENTS_DIR}/boundaries.ndjson" << 'EOF'
{"event_id": "evt-bound-001", "op": "credit", "account": "boundary", "amount": 1}
{"event_id": "evt-bound-002", "op": "credit", "account": "boundary", "amount": 999999}
{"event_id": "evt-bound-003", "op": "debit", "account": "boundary", "amount": 500000}
{"event_id": "evt-bound-004", "op": "credit", "account": "boundary2", "amount": 1}
{"event_id": "evt-bound-005", "op": "debit", "account": "boundary2", "amount": 1}
{"event_id": "evt-bound-006", "op": "credit", "account": "boundary3", "amount": 2147483647}
{"event_id": "evt-bound-007", "op": "debit", "account": "boundary3", "amount": 1073741823}
EOF

# ============================================================================
# File 18: Special characters in account names
# ============================================================================
cat > "${EVENTS_DIR}/special_chars.ndjson" << 'EOF'
{"event_id": "evt-spec-001", "op": "credit", "account": "account_with_underscores", "amount": 100}
{"event_id": "evt-spec-002", "op": "credit", "account": "account-with-dashes", "amount": 200}
{"event_id": "evt-spec-003", "op": "credit", "account": "account.with.dots", "amount": 300}
{"event_id": "evt-spec-004", "op": "credit", "account": "account123numbers", "amount": 400}
{"event_id": "evt-spec-005", "op": "debit", "account": "account_with_underscores", "amount": 50}
{"event_id": "evt-spec-006", "op": "debit", "account": "account-with-dashes", "amount": 100}
EOF

# ============================================================================
# File 19: Interleaved duplicates across multiple files
# ============================================================================
cat > "${EVENTS_DIR}/interleaved.ndjson" << 'EOF'
{"event_id": "evt-001", "op": "credit", "account": "alice", "amount": 100}
{"event_id": "evt-003", "op": "debit", "account": "alice", "amount": 30}
{"event_id": "evt-008", "op": "credit", "account": "alice", "amount": 50}
{"event_id": "evt-011", "op": "debit", "account": "alice", "amount": 25}
{"event_id": "evt-inter-001", "op": "credit", "account": "interleaved", "amount": 500}
{"event_id": "evt-inter-002", "op": "debit", "account": "interleaved", "amount": 200}
{"event_id": "evt-inter-003", "op": "credit", "account": "interleaved", "amount": 300}
{"event_id": "evt-inter-004", "op": "debit", "account": "interleaved", "amount": 150}
EOF

# ============================================================================
# File 20: Final complexity - maximum edge cases
# ============================================================================
cat > "${EVENTS_DIR}/final.ndjson" << 'EOF'
{"event_id": "evt-final-001", "op": "credit", "account": "final1", "amount": 10000}
{"event_id": "evt-final-002", "op": "debit", "account": "final1", "amount": 5000}
{"event_id": "evt-final-003", "op": "credit", "account": "final1", "amount": 2500}
{"event_id": "evt-final-004", "op": "debit", "account": "final1", "amount": 1250}
{"event_id": "evt-final-005", "op": "credit", "account": "final2", "amount": 5000}
{"event_id": "evt-final-006", "op": "debit", "account": "final2", "amount": 2000}
{"event_id": "evt-final-007", "op": "credit", "account": "final2", "amount": 1000}
{"event_id": "evt-final-008", "op": "debit", "account": "final2", "amount": 500}
{"event_id": "evt-final-009", "op": "credit", "account": "final3", "amount": 7500}
{"event_id": "evt-final-010", "op": "debit", "account": "final3", "amount": 3750}
{"event_id": "evt-final-011", "op": "credit", "account": "final3", "amount": 1875}
{"event_id": "evt-final-012", "op": "debit", "account": "final3", "amount": 937}
EOF

echo "Generated $(find "${EVENTS_DIR}" -type f -name "*.ndjson" | wc -l) event files in ${EVENTS_DIR}"
echo "Total event files: $(find "${EVENTS_DIR}" -type f | wc -l)"
