#!/bin/sh
# One-command install for Linux. Does not turn on start-with-session.
set -eu
cd "$(dirname "$0")"

if command -v uv >/dev/null 2>&1; then
  uv venv --python python3 .venv
  uv pip install --python .venv/bin/python -r requirements.txt
elif python3 -m venv .venv; then
  .venv/bin/pip install -r requirements.txt
else
  echo "Need either uv, or python3-venv (Debian: apt install python3-venv)." >&2
  exit 1
fi

echo "Installed."
echo "Start with:"
echo "  .venv/bin/python -m wake_sleep"
echo "Or try the sample list:"
echo "  .venv/bin/python -m wake_sleep --config config.example.json"
echo "Start-with-session stays off until you tick it in the window."
