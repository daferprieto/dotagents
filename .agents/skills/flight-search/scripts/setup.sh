#!/usr/bin/env bash
# Prepara el entorno de la skill una sola vez.
set -euo pipefail
cd "$(dirname "$0")/.."
if ! command -v uv >/dev/null 2>&1; then
  echo "falta 'uv': https://docs.astral.sh/uv/getting-started/installation/" >&2
  exit 1
fi
[ -d .venv ] || uv venv -q .venv
uv pip install -q --python .venv/bin/python flights click
echo "listo: ./.venv/bin/python scripts/flightcache.py cache"
