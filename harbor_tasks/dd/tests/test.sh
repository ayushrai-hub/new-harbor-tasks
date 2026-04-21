#!/usr/bin/env bash
set -euo pipefail

python -m pip install --no-cache-dir uv==0.9.5
export PATH="$HOME/.local/bin:$PATH"

mkdir -p /logs/verifier 2>/dev/null || true

set +e
uvx \
  -p 3.13 \
  -w pytest==8.4.1 \
  -w pytest-json-ctrf==0.3.5 \
  -w psutil==7.2.1 \
  pytest /tests/test_outputs.py -rA

if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt 2>/dev/null || true
else
  echo 0 > /logs/verifier/reward.txt 2>/dev/null || true
fi
