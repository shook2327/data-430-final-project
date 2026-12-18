#!/usr/bin/env bash
set -euo pipefail

wait_for_health() {
    local url="$1"
    for attempt in {1..30}; do
        if curl -fsS --max-time 3 "$url" >/dev/null 2>&1; then
            echo "Healthy: $url"
            return 0
        fi
        sleep 3
    done

    echo "Health check failed: $url" >&2
    return 1
}

echo "Starting DATA 430 infrastructure..."

docker start project2_postgres project2_spark_master
sleep 15

docker start project2_spark_worker
sleep 10

echo "Starting Envoy sidecars..."
docker start final_sidecar_1 final_sidecar_2

echo "Starting backend instances..."
docker start final_backend_1 final_backend_2

wait_for_health http://localhost:15001/health
wait_for_health http://localhost:15002/health

echo "Starting Envoy gateway..."
docker start final_gateway

wait_for_health http://localhost:10000/health

echo "DATA 430 final project is running."
docker ps --format "table {{.Names}}\t{{.Status}}"
