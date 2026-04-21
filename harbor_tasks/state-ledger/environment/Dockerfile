# Terminal-Bench Task: Temporal State Ledger Reconstruction
# Base Dockerfile that sets up the environment with required tools and test data.
#
# IMPORTANT: Do NOT copy solution/ or tests/ into the image.
# The harness mounts these at runtime.

FROM python:3.13-slim-bookworm

# Avoid interactive prompts
ENV DEBIAN_FRONTEND=noninteractive

# Install required system tools
RUN apt-get update && apt-get install -y --no-install-recommends \
    coreutils \
    grep \
    sed \
    gawk \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Install uv (pinned)
RUN curl -LsSf https://astral.sh/uv/0.5.13/install.sh | sh
ENV PATH="/root/.local/bin:$PATH"

# Test dependencies will be installed in tests/test.sh at runtime

# Fix bash "Inappropriate ioctl" noise by disabling job control globally
# This is a cleaner approach than wrapping the binary
RUN echo "set +m" >> /etc/bash.bashrc

WORKDIR /app

# Create the test input file - ledger.log with various test cases
# This file contains:
# - Valid records, Malformed records, Duplicate IDs, Missing OPEN/CLOSE, State violations, Time ordering
# Using a single line printf for maximum robustness during build
# Create a complex ledger.log for testing the extreme rules
RUN printf "10|r001|vault_a|OPEN|0\n\
10|r002|vault_b|OPEN|0\n\
10|r003|vault_c|OPEN|0\n\
20|r004|vault_a|SET|1000\n\
30|r005|vault_a|XFER:tx_v1|vault_b|500\n\
30|r006|vault_b|ASSERT:tx_v1|500\n\
40|r007|vault_b|XFER:tx_f1|vault_c|100\n\
40|r008|vault_c|ASSERT:tx_f1|999\n\
45|r008b|vault_c|ASSERT:tx_v3|100\n\
50|r009|vault_b|ASSERT|500\n\
90|r010|vault_a|SET|10000\n\
100|r011|vault_a|ADD|500\n\
110|r012|vault_c|SYNC|vault_a\n\
110|r013|vault_c|CLOSE|0\n\
150|r014|vault_a|SET:tx_v2|2000\n\
150|r015|vault_b|SYNC:tx_v2|vault_a\n\
150|r016|vault_b|ASSERT:tx_v2|2000\n\
200|r017|vault_a|SUB|100\n\
200|r018|vault_b|SYNC|vault_a\n\
300|r019|vault_a|CLOSE|0\n\
300|r020|vault_b|CLOSE|0\n\
400|r-dup|extra|OPEN|0\n\
400|r-dup|extra|ADD|100\n\
400|r-dup|extra|OPEN|0\n\
500|r-bad|broken|ADD:tx_err|100\n\
501|r-bad-2|broken|OPEN:tx_err|0\n\
502|r-bad-err|broken|INVALID_OP:tx_err|BAD\n\
600|r-norm-1|norm|OPEN|0\n\
 610 | r-norm-2 | norm || ADD || 5000 \n\
620|r-cap-1|cap|OPEN|0\n\
630|r-cap-2|cap|SET|2000000\n\
640|r-cap-3|cap|ADD|500000\n\
650|r-cap-4|cap|SUB|3000000\n\
700|r-miss-1|missing|ADD|100\n\
800|r-mul-1|mul_ent|OPEN|0\n\
810|r-mul-2|mul_ent|SET|1000\n\
820|r-mul-3|mul_ent|MUL|5\n\
830|r-xfer-tgt-1|xfer_src|OPEN|0\n\
830|r-xfer-tgt-2|xfer_tgt|OPEN|0\n\
840|r-xfer-tgt-3|xfer_tgt|SET|999000\n\
850|r-xfer-tgt-4|xfer_src|SET|5000\n\
860|r-xfer-tgt-5|xfer_src|XFER|xfer_tgt|5000\n\
900|r-time-dup-open|time_ent|OPEN|0\n\
910|r-time-dup|time_ent|ADD|200\n\
920|r-time-dup|time_ent|ADD|100\n\
950|r-lex-dup-open|lex_ent|OPEN|0\n\
960|r-lex-dup|lex_ent|ADD|100\n\
 960|r-lex-dup|lex_ent|ADD|100\n\
970|r-few-fields-1\n\
970|r-few-fields-2|only\n\
970|r-few-fields-3|only|two\n\
1000|r-xfer-src-1|xfer_src_clamp|OPEN|0\n\
1000|r-xfer-src-2|xfer_tgt_clamp|OPEN|0\n\
1010|r-xfer-src-3|xfer_src_clamp|SET|100\n\
1020|r-xfer-src-4|xfer_src_clamp|XFER|xfer_tgt_clamp|500\n\
1100|r-repair-1|repair_ent_1|ADD|200\n\
1110|r-repair-2|repair_ent_2|SET|300\n\
1120|r-repair-3|repair_ent_3|ADD|400\n\
1200|r-overlap-1|overlap_a|OPEN:tx_overlap_1|0\n\
1200|r-overlap-2|overlap_b|OPEN:tx_overlap_2|0\n\
1200|r-overlap-3|overlap_a|SET:tx_overlap_1|5000\n\
1200|r-overlap-4|overlap_b|SYNC:tx_overlap_2|overlap_a\n\
1200|r-overlap-5|overlap_b|ASSERT:tx_overlap_2|5000\n\
1300|r-cascade-1|cascade_a|OPEN:tx_cascade_base|0\n\
1300|r-cascade-2|cascade_a|SET:tx_cascade_base|10000\n\
1301|r-cascade-3|cascade_b|OPEN:tx_cascade_dep|0\n\
1301|r-cascade-4|cascade_b|SYNC:tx_cascade_dep|cascade_a\n\
1301|r-cascade-5|cascade_b|ASSERT:tx_cascade_dep|10000\n\
1302|r-cascade-6|cascade_c|OPEN:tx_cascade_final|0\n\
1302|r-cascade-7|cascade_c|SYNC:tx_cascade_final|cascade_b\n\
1302|r-cascade-8|cascade_c|ASSERT:tx_cascade_final|10000\n\
1350|r-cascade-fail-1|cascade_base|OPEN:tx_cascade_fail|0\n\
1350|r-cascade-fail-2|cascade_base|SET:tx_cascade_fail|5000\n\
1350|r-cascade-fail-3|cascade_base|ASSERT:tx_cascade_fail|9999\n\
1351|r-cascade-fail-4|cascade_dep|OPEN:tx_cascade_fail_dep|0\n\
1351|r-cascade-fail-5|cascade_dep|SYNC:tx_cascade_fail_dep|cascade_base\n\
1400|r-norm-special-1|special_ent|OPEN|0\n\
1400|r-norm-special-2|special_ent|SET|12345\n\
1401|  |||r-norm-special-3|||special_ent|||ADD|||1000|||\n\
1402|r-norm-special-4|  special_ent  |  ADD  |  500  \n\
1500|r-decay-multi-1|decay_multi|OPEN|0\n\
1500|r-decay-multi-2|decay_multi|SET|100000\n\
1600|r-decay-multi-3|decay_multi|ADD|50000\n\
1700|r-decay-multi-4|decay_multi|ADD|30000\n\
1800|r-decay-multi-5|decay_multi|CLOSE|0\n" > /app/ledger.log

# Ensure /logs directories exist for agent logging
RUN mkdir -p /logs/agent /logs/verifier && chmod -R 777 /logs

# Do NOT copy solution/ or tests/ here - the harness handles that
