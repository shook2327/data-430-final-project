# DATA 430 Final Project - Deployment Guide

## 1. Prerequisites

The final project builds upon the PostgreSQL and Apache
Spark infrastructure created during DATA 430 Project 2.

Required components:

- Docker Desktop
- Git
- Python 3.12
- Project 2 PostgreSQL database and populated tables
- Project 2 Spark master and worker
- Docker network named project2_default

The tested development platform was an Intel MacBook
Pro running macOS.

## 2. Clone the Repository

```bash
git clone https://github.com/shook2327/data-430-final-project.git
cd data-430-final-project
```

## 3. Configure Python

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r service/requirements.txt
```

For local testing, install Pytest, pytest-asyncio,
HTTPX, and Locust if not already installed.

## 4. Configure Environment Variables

If no local environment file exists:

```bash
cp .env.example .env
```

Edit the local .env file with the appropriate
PostgreSQL connection settings.

Required configuration:

| Variable | Description |
|---|---|
| POSTGRES_DSN | PostgreSQL connection string |
| POSTGRES_SCHEMA | Database schema, normally public |
| SPARK_MASTER | Spark master connection URL |
| BACKEND_INSTANCE | Backend instance identifier |
| BACKEND_HOST | Backend listener address |
| BACKEND_PORT | Backend listener port |
| SPARK_STATUS_URL | Spark master status endpoint |

Verified Spark and backend settings:

```text
POSTGRES_SCHEMA=public
SPARK_MASTER=spark://spark-master:7077
SPARK_STATUS_URL=http://spark-master:8080/json/
BACKEND_HOST=127.0.0.1
```

The PostgreSQL connection string must use a hostname
reachable from the Docker network and the internal
PostgreSQL port, rather than the host-mapped port.

Never commit the local .env file or database credentials.

## 5. Start Existing Project 2 Infrastructure

```bash
docker start project2_postgres project2_spark_master
```

Wait for the master and database to initialize.

```bash
docker start project2_spark_worker
docker network inspect project2_default
```

Verify that PostgreSQL and Spark are running.

```bash
docker ps
```

If Project 2 infrastructure has not already been
created, deploy it and populate the database using
the original Project 2 setup before continuing.

## 6. Build the Backend Image

Build the image from the final project root directory.

```bash
docker build -t data430-final-backend:1.1 service/
```

The Dockerfile installs Python dependencies, Java 17,
networking utilities, and the FastAPI application.

The application listens on the loopback interface
within the shared sidecar network namespace.

The Java path in the Dockerfile was configured for
the tested AMD64 environment. Other architectures
may require an adjustment to JAVA_HOME.

## 7. Create Envoy Sidecars

The following container creation commands are intended
for an initial deployment where final project containers
do not already exist.

If the containers already exist, use docker start
instead of recreating them.

Create sidecar instance 1:

```bash
docker run -d \
  --name final_sidecar_1 \
  --network project2_default \
  -p 127.0.0.1:15001:15001 \
  -p 127.0.0.1:9902:9902 \
  -v "$PWD/envoy:/cfg:ro" \
  envoyproxy/envoy:v1.31-latest \
  -c /cfg/sidecar-1.yaml \
  --base-id 1 \
  --log-level info
```

Create sidecar instance 2:

```bash
docker run -d \
  --name final_sidecar_2 \
  --network project2_default \
  -p 127.0.0.1:15002:15002 \
  -p 127.0.0.1:9903:9903 \
  -v "$PWD/envoy:/cfg:ro" \
  envoyproxy/envoy:v1.31-latest \
  -c /cfg/sidecar-2.yaml \
  --base-id 2 \
  --log-level info
```

Envoy configuration files are mounted read-only.

## 8. Create FastAPI Backend Instances

Backend instance 1 shares the network namespace of
sidecar instance 1 and listens on port 8000.

```bash
docker run -d \
  --name final_backend_1 \
  --network container:final_sidecar_1 \
  --env-file .env \
  -e BACKEND_INSTANCE=instance-1 \
  -e BACKEND_HOST=127.0.0.1 \
  -e BACKEND_PORT=8000 \
  data430-final-backend:1.1
```

Backend instance 2 shares the network namespace of
sidecar instance 2 and listens on port 8001.

```bash
docker run -d \
  --name final_backend_2 \
  --network container:final_sidecar_2 \
  --env-file .env \
  -e BACKEND_INSTANCE=instance-2 \
  -e BACKEND_HOST=127.0.0.1 \
  -e BACKEND_PORT=8001 \
  data430-final-backend:1.1
```

No backend application ports are published directly
to the host.

After initialization, verify sidecar health:

```bash
curl http://localhost:15001/health
curl http://localhost:15002/health
```

Both responses should indicate healthy PostgreSQL
and Spark connectivity.

## 9. Create the Envoy API Gateway

```bash
docker run -d \
  --name final_gateway \
  --network project2_default \
  -p 127.0.0.1:10000:10000 \
  -p 127.0.0.1:9901:9901 \
  -v "$PWD/envoy:/cfg:ro" \
  envoyproxy/envoy:v1.31-latest \
  -c /cfg/gateway.yaml \
  --base-id 0 \
  --log-level info
```

## 10. Verify the Deployment

Verify gateway health:

```bash
curl -i http://localhost:10000/health
```

Confirm that the API can retrieve PostgreSQL tables:

```bash
curl http://localhost:10000/api/tables
```

Check distribution across the two backend instances:

```bash
for i in {1..10}; do
  curl -s http://localhost:10000/health
  echo
done
```

Verify that all eight project containers are running:

```bash
docker ps --format "table {{.Names}}\t{{.Status}}"
```

## 11. Run Automated Tests

With the Python virtual environment activated and
the application running:

```bash
python -m pytest tests/ -v
```

The verified project test suite contained 30 tests,
all of which passed.

## 12. Monitoring

Gateway cluster health:

```bash
curl http://localhost:9901/clusters
```

Gateway statistics:

```bash
curl http://localhost:9901/stats
```

Prometheus-compatible metrics:

```bash
curl http://localhost:9901/stats/prometheus
```

Container logs:

```bash
docker logs final_gateway
docker logs final_sidecar_1
docker logs final_sidecar_2
```

## 13. Restarting an Existing Deployment

Start infrastructure first:

```bash
docker start project2_postgres project2_spark_master
```

Wait for initialization before proceeding.

```bash
docker start project2_spark_worker
```

Start the sidecars and backend applications:

```bash
docker start final_sidecar_1 final_sidecar_2
docker start final_backend_1 final_backend_2
```

Verify both sidecars are healthy before starting
the gateway:

```bash
docker start final_gateway
```

Confirm application health:

```bash
curl http://localhost:10000/health
```

## 14. Stopping the Final Project

Stop the gateway and backend applications before
stopping the sidecars.

```bash
docker stop final_gateway
docker stop final_backend_1 final_backend_2
docker stop final_sidecar_1 final_sidecar_2
```

Project 2 PostgreSQL and Spark services may remain
running if required by other coursework.

Stopping containers does not remove them or delete
their associated data.

## 15. Deployment Verification Status

The existing deployment and restart process were
successfully verified on December 18, 2026.

The initial container creation commands in this
guide were reconstructed from the inspected working
container configuration. They have not been
independently retested on a clean installation.

The guide assumes access to the original Project 2
database, populated tables, and Spark infrastructure.

