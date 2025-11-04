#!/usr/bin/env bash
set -euo pipefail

# Prefer virtualenv python if present
if [[ -x ".venv/bin/python" ]]; then
  PY=".venv/bin/python"
elif [[ -x "venv/bin/python" ]]; then
  PY="venv/bin/python"
else
  PY="python"
fi

export PYTHONPATH="src"
exec "$PY" -m nhcc_bot.app "$@"
