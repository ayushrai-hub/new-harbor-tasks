#!/bin/bash

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    exit 1
fi

# Create logs directory if it doesn't exist
mkdir -p /logs/verifier 2>/dev/null || true

# Remove any pre-existing reward file
rm -f /logs/verifier/reward.txt 2>/dev/null || true

# Install test dependencies using uv pip (works with old uv versions)
echo "Installing test dependencies..."
uv pip install --system pytest==8.4.1 pytest-json-ctrf==0.3.5

# Run tests (don't exit on error, we need to write reward.txt)
set +e
echo "Running pytest..."
pytest --ctrf /logs/verifier/ctrf.json /tests/test_outputs.py -rA
STATUS=$?
set -e

# Always create reward.txt regardless of test outcome
if [ $STATUS -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

exit $STATUS
