#!/usr/bin/env bash
# One-command public integration evaluation (maturity level 5 evidence).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="${ROOT}/src${PYTHONPATH:+:$PYTHONPATH}"
export POSTGRES_HOST="${POSTGRES_HOST:-localhost}"
export POSTGRES_PORT="${POSTGRES_PORT:-5432}"
export POSTGRES_USER="${POSTGRES_USER:-barekat}"
export POSTGRES_PASSWORD="${POSTGRES_PASSWORD:-barekat_secret}"
export POSTGRES_DB="${POSTGRES_DB:-barekat_health}"
python -m barekat.evaluate_public --work-dir "${BAREKAT_EVAL_WORK_DIR:-evaluation/public_run}" --figures "$@"