#!/usr/bin/env bash
# Submit N jobs concurrently (requires running stack)
set -euo pipefail

API_URL="${API_URL:-http://localhost/api}"
N="${1:-20}"

echo "Submitting $N concurrent jobs..."
for i in $(seq 1 "$N"); do
  curl -sf -X POST "${API_URL}/submissions" \
    -H "Content-Type: application/json" \
    -d "{\"language\":\"python\",\"code\":\"print($i)\"}" &
done
wait
echo "All submitted. Check: docker compose logs worker-service"
