#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

USERS="${1:-10}"
SPAWN_RATE="${2:-2}"
DURATION="${3:-60s}"

HOST="http://localhost:10000"

PYTHON="$ROOT/.venv/bin/python"

if [ ! -x "$PYTHON" ]; then
    PYTHON="python3"
fi

curl -fsS "$HOST/health" >/dev/null

TEMP_DIR="$(mktemp -d /tmp/data430-load-XXXXXX)"
RESULT_DIR="$ROOT/load/results/$(basename "$TEMP_DIR")"

echo "Users: $USERS"
echo "Spawn rate: $SPAWN_RATE"
echo "Duration: $DURATION"
echo "Temporary output: $TEMP_DIR"

STATUS=0

"$PYTHON" -m locust \
    -f "$ROOT/load/locustfile.py" \
    --headless \
    --host "$HOST" \
    -u "$USERS" \
    -r "$SPAWN_RATE" \
    -t "$DURATION" \
    --csv "$TEMP_DIR/results" \
    --html "$TEMP_DIR/report.html" \
    || STATUS=$?

mkdir -p "$RESULT_DIR"
cp -R "$TEMP_DIR"/. "$RESULT_DIR/"

echo "Results saved to: $RESULT_DIR"

exit "$STATUS"
