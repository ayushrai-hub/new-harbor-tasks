#!/bin/bash

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    exit 1
fi

# Remove any pre-existing reward file so the final reward is derived only from test outcomes.
rm -f /logs/verifier/reward.txt 2>/dev/null || true

# Install uv/uvx at test time (pinned) if not present in the runtime image.
if ! command -v uvx >/dev/null 2>&1; then
  python3 - <<'PY'
import urllib.request

url = "https://astral.sh/uv/0.9.5/install.sh"
dest = "/tmp/uv-install.sh"
urllib.request.urlretrieve(url, dest)
print(dest)
PY
  sh /tmp/uv-install.sh
  if [ -x "$HOME/.local/bin/uv" ]; then
    ln -sf "$HOME/.local/bin/uv" /usr/local/bin/uv
  fi
  if [ -x "$HOME/.local/bin/uvx" ]; then
    ln -sf "$HOME/.local/bin/uvx" /usr/local/bin/uvx
  fi
fi

# Don't change anything below this line
uvx \
  -p 3.13 \
  -w pytest==8.4.1 \
  -w pytest-json-ctrf==0.3.5 \
  pytest --ctrf /logs/verifier/ctrf.json /tests/test_outputs.py -rA

STATUS=$?
if [ $STATUS -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

exit $STATUS
