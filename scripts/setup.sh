#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

echo "Starting brokers..."
docker compose up -d

echo "Waiting for healthchecks..."
for i in {1..30}; do
  if docker compose ps | grep -q "(healthy)"; then
    rabbit_ok=$(docker compose exec -T rabbitmq rabbitmq-diagnostics -q ping 2>/dev/null && echo ok || true)
    redis_ok=$(docker compose exec -T redis redis-cli ping 2>/dev/null | grep -q PONG && echo ok || true)
    if [[ -n "${rabbit_ok:-}" && -n "${redis_ok:-}" ]]; then
      break
    fi
  fi
  sleep 2
done

if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
pip install -q -r requirements.txt

echo "Ready. Run: ./scripts/run_all.sh"
