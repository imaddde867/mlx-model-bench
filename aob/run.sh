#!/bin/bash
# Run one pilot stage on the Mac, keeping it awake: aob/run.sh setup|smoke|sessions|score
set -euo pipefail
cd "$(dirname "$0")/.."
: "${1:?usage: aob/run.sh setup|smoke|sessions|score [--model ID] [--session sN]}"
if [ -x .venv-mlxlm/bin/python ]; then
  exec caffeinate -dims .venv-mlxlm/bin/python aob/driver.py "$@"
else
  exec caffeinate -dims uv run --no-project --python 3.12 python aob/driver.py "$@"
fi
