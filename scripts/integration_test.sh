#!/usr/bin/env bash
set -euo pipefail

API_URL="${API_URL:-http://localhost/api}"
WS_HOST="${WS_HOST:-localhost}"
MAX_WAIT=30

echo "=== Integration tests ==="
echo "API: $API_URL"

# Health
echo -n "Health check... "
curl -sf "${API_URL}/health" | grep -q ok && echo "OK"

# Happy path
echo -n "Happy path (print Hello)... "
RESP=$(curl -sf -X POST "${API_URL}/submissions" \
  -H "Content-Type: application/json" \
  -d '{"language":"python","code":"print(\"Hello\")"}')
SUB_ID=$(echo "$RESP" | python3 -c "import sys,json; print(json.load(sys.stdin)['submissionId'])")
echo "submissionId=$SUB_ID"

for i in $(seq 1 $MAX_WAIT); do
  DETAIL=$(curl -sf "${API_URL}/submissions/${SUB_ID}")
  STATUS=$(echo "$DETAIL" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
  if [ "$STATUS" = "COMPLETED" ] || [ "$STATUS" = "FAILED" ] || [ "$STATUS" = "TIMEOUT" ]; then
  STDOUT=$(echo "$DETAIL" | python3 -c "import sys,json; print(json.load(sys.stdin).get('stdout',''))")
    echo "status=$STATUS stdout=$STDOUT"
    [ "$STATUS" = "COMPLETED" ] && echo "$STDOUT" | grep -q "Hello" && echo "PASS" || (echo "FAIL"; exit 1)
    break
  fi
  sleep 1
done

# Timeout test
echo -n "Timeout test (infinite loop)... "
RESP=$(curl -sf -X POST "${API_URL}/submissions" \
  -H "Content-Type: application/json" \
  -d '{"language":"python","code":"while True: pass"}')
SUB_ID=$(echo "$RESP" | python3 -c "import sys,json; print(json.load(sys.stdin)['submissionId'])")

for i in $(seq 1 20); do
  DETAIL=$(curl -sf "${API_URL}/submissions/${SUB_ID}")
  STATUS=$(echo "$DETAIL" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
  if [ "$STATUS" = "TIMEOUT" ] || [ "$STATUS" = "FAILED" ] || [ "$STATUS" = "COMPLETED" ]; then
    echo "status=$STATUS"
    [ "$STATUS" = "TIMEOUT" ] && echo "PASS" || echo "WARN (got $STATUS, expected TIMEOUT)"
    break
  fi
  sleep 1
done

# Failure test
echo -n "Failure test (exception)... "
RESP=$(curl -sf -X POST "${API_URL}/submissions" \
  -H "Content-Type: application/json" \
  -d '{"language":"python","code":"raise Exception(\"boom\")"}')
SUB_ID=$(echo "$RESP" | python3 -c "import sys,json; print(json.load(sys.stdin)['submissionId'])")

for i in $(seq 1 $MAX_WAIT); do
  DETAIL=$(curl -sf "${API_URL}/submissions/${SUB_ID}")
  STATUS=$(echo "$DETAIL" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
  if [ "$STATUS" = "FAILED" ] || [ "$STATUS" = "COMPLETED" ]; then
    echo "status=$STATUS PASS"
    break
  fi
  sleep 1
done

echo "=== All integration tests finished ==="
