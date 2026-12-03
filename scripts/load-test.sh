#!/usr/bin/env bash
# Generates traffic so the Grafana dashboard has data. Usage: ./scripts/load-test.sh [seconds]
DURATION=${1:-120}
URL=${URL:-http://localhost:30080}
END=$((SECONDS + DURATION))
echo "Sending traffic to $URL for ${DURATION}s..."
while [ $SECONDS -lt $END ]; do
  curl -s "$URL/" >/dev/null &
  curl -s "$URL/api/items" >/dev/null &
  curl -s "$URL/api/slow" >/dev/null &
  curl -s -X POST -H 'Content-Type: application/json' -d '{"name":"x"}' "$URL/api/items" >/dev/null &
  curl -s -X POST -H 'Content-Type: application/json' -d '{}' "$URL/api/items" >/dev/null &   # 400s
  curl -s "$URL/does-not-exist" >/dev/null &                                                  # 404s
  wait
  sleep 0.2
done
echo "Done."
