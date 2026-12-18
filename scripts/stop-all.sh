#!/usr/bin/env bash
set -euo pipefail

echo "Stopping Envoy gateway..."
docker stop final_gateway

echo "Stopping backend instances..."
docker stop final_backend_1 final_backend_2

echo "Stopping Envoy sidecars..."
docker stop final_sidecar_1 final_sidecar_2

echo "Final project services stopped."
echo "Project 2 PostgreSQL and Spark infrastructure preserved."
