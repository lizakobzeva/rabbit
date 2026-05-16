#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

# shellcheck disable=SC1091
source .venv/bin/activate

echo "=== Full experiment suite (may take 30+ min) ==="
python scripts/run_experiments.py --scenario all --duration 30

echo "=== Docker resource snapshot (optional) ==="
docker stats --no-stream rabbitmq redis 2>/dev/null || true

python scripts/generate_report.py
echo "Done. See REPORT.md and results/"
