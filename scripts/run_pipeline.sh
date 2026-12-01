#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="/opt/homebrew/opt/postgresql@16/bin:${PATH:-}"
if [[ -f .env ]]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi
export DATABASE_URL="${DATABASE_URL:-postgresql://localhost:5432/energy_dq}"
export BDG2_DATA_DIR="${BDG2_DATA_DIR:-${BDG2_DATA:-${HOME}/.cache/bdg2-inspect}}"
mkdir -p logs
exec .venv/bin/python -m src.pipeline
