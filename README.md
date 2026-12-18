# DATA 430 Final Project
## Envoy API Gateway and Sidecar Architecture

**Author:** Jennifer Shook  
**Course:** DATA 430 - Data Engineering Practicum  
**University:** Franklin University  
**Date:** December 2026  

## Project Overview

This individual project demonstrates a containerized REST API
architecture using Envoy Proxy as both an edge API gateway
and a sidecar proxy.

The application integrates a FastAPI backend with existing
PostgreSQL and Apache Spark infrastructure developed during
DATA 430 Project 2.

The system demonstrates load balancing, automatic failover,
health checking, retries, timeouts, circuit breaking, rate
limiting, observability, and automated performance testing.

## Project Objectives

- Develop a REST API using FastAPI.
- Integrate PostgreSQL and distributed Spark processing.
- Configure Envoy as an edge API gateway.
- Implement the Envoy sidecar pattern.
- Distribute requests across two backend instances.
- Provide automatic failure detection and recovery.
- Implement resilience and traffic management policies.
- Monitor requests using access logs, statistics, and
  Prometheus-compatible metrics.
- Validate functionality through automated and manual
  integration testing.
- Evaluate application performance using Locust.

## System Architecture

```mermaid
flowchart TD
    Client[API Client] --> Gateway[Envoy Gateway - Port 10000]
    Gateway --> Sidecar1[Envoy Sidecar 1 - Port 15001]
    Gateway --> Sidecar2[Envoy Sidecar 2 - Port 15002]
    Sidecar1 --> Backend1[FastAPI Instance 1]
    Sidecar2 --> Backend2[FastAPI Instance 2]
    Backend1 --> DB[(PostgreSQL)]
    Backend2 --> DB
    Backend1 --> Spark[Spark Master]
    Backend2 --> Spark
    Spark --> Worker[Spark Worker]
```

Regular API traffic is distributed across healthy backend
instances. Spark requests use a dedicated routing cluster
to preserve access to Spark job state.

The backend instances do not publish application ports
directly to the host. Envoy sidecars provide the proxied
access points.

The application reuses the `project2_default` Docker
network and the PostgreSQL and Spark infrastructure
from Project 2.

## Technology Stack

| Technology | Version or Purpose |
|---|---|
| Python | 3.12.10 |
| FastAPI | REST API framework |
| Uvicorn | ASGI application server |
| PostgreSQL | 16 |
| Apache Spark | 3.5.6 |
| PySpark | 3.5.6 |
| Envoy Proxy | 1.31 |
| Docker | Containerized deployment |
| Docker Compose | Existing Project 2 infrastructure |
| Pytest | 9.2.0 |
| Locust | 2.48.0 |
| Git and GitHub | Version control |

## Repository Structure

```text
Final Project/
├── README.md
├── .env.example
├── docs/
├── envoy/
│   ├── gateway.yaml
│   ├── sidecar-1.yaml
│   └── sidecar-2.yaml
├── service/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py
│       ├── db.py
│       ├── spark.py
│       └── routes/
├── tests/
├── load/
│   ├── locustfile.py
│   ├── locust_rate_limit.py
│   └── results/
├── evidence/
└── scripts/
```

## Prerequisites

- Git
- Python 3.12
- Docker Desktop
- Configured Project 2 PostgreSQL and Spark infrastructure
- Project-specific environment variables

The original development and testing environment was an
Intel MacBook Pro running macOS with approximately
7.75 GiB of memory allocated to Docker.

## Environment Configuration

Create a local `.env` file using `.env.example` as a
template if one has not already been configured.

Required configuration variables include:

- POSTGRES_DSN
- POSTGRES_SCHEMA
- SPARK_MASTER
- BACKEND_INSTANCE
- BACKEND_HOST
- BACKEND_PORT
- SPARK_STATUS_URL

Database credentials are stored in the local environment
configuration and must not be committed to GitHub.

## Starting an Existing Deployment

The following commands restart the previously configured
Project 2 and final project containers.

Start PostgreSQL and the Spark master:

```bash
docker start project2_postgres project2_spark_master
```

Allow the infrastructure to initialize, then start the
Spark worker:

```bash
docker start project2_spark_worker
```

Start the Envoy sidecars and FastAPI backend instances:

```bash
docker start final_sidecar_1 final_sidecar_2
docker start final_backend_1 final_backend_2
```

Verify backend health:

```bash
curl -s http://localhost:15001/health
curl -s http://localhost:15002/health
```

After both instances become healthy, start the gateway:

```bash
docker start final_gateway
```

Verify the gateway:

```bash
curl -i http://localhost:10000/health
```

These startup commands assume the containers have already
been created and configured.

## Service Ports

| Service | Host Port |
|---|---:|
| Envoy API Gateway | 10000 |
| Gateway Admin Interface | 9901 |
| Sidecar Instance 1 | 15001 |
| Sidecar Instance 1 Admin | 9902 |
| Sidecar Instance 2 | 15002 |
| Sidecar Instance 2 Admin | 9903 |
| PostgreSQL | 5434 |
| Spark Master | 7077 |
| Spark Master Web UI | 8082 |

The gateway and sidecar host ports are bound to the
local loopback interface in the tested deployment.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /health | Application and dependency health |
| GET | /api/tables | List PostgreSQL tables |
| GET | /api/tables/{name}/schema | Retrieve table schema |
| POST | /api/query | Execute an approved read-only query |
| POST | /api/spark/jobs | Submit a Spark processing job |
| GET | /api/spark/jobs/{job_id} | Retrieve Spark job status |
| GET | /api/slow | Simulate a delayed response |
| GET | /api/fail | Simulate an HTTP failure |

### Example Requests

Check application health:

```bash
curl http://localhost:10000/health
```

Retrieve PostgreSQL tables:

```bash
curl http://localhost:10000/api/tables
```

Retrieve the products table schema:

```bash
curl http://localhost:10000/api/tables/products/schema
```

Submit a Spark job:

```bash
curl -X POST http://localhost:10000/api/spark/jobs \
  -H "Content-Type: application/json" \
  -d '{"number":100}'
```

The verified Spark test processed 100 rows and returned
a calculated sum of 5050.

## Resilience and Traffic Management

The Envoy implementation includes:

- Active upstream health checking
- Load balancing across healthy backend instances
- Automatic backend failover and reintegration
- Dedicated Spark routing
- Automatic retries with exponential backoff
- Per-attempt and overall request timeouts
- Circuit breaking
- Local rate limiting
- Request ID propagation
- JSON access logging

### Verified Gateway Settings

| Configuration | Value |
|---|---:|
| Overall standard request timeout | 15 seconds |
| Per-attempt timeout | 5 seconds |
| Maximum retries | 3 |
| Standard sidecar timeout | 30 seconds |
| Rate limiter token bucket capacity | 100 |
| Rate limiter replenishment | 100 tokens/second |

## Observability

Envoy exposes administration endpoints for monitoring
cluster health, request statistics, configuration, and
Prometheus-compatible metrics.

Example requests:

```bash
curl http://localhost:9901/clusters
curl http://localhost:9901/stats
curl http://localhost:9901/stats/prometheus
```

Access logs and request identifiers support request
tracing across the gateway, sidecars, and backends.

## Automated Testing

With the application running and the Python environment
configured, execute:

```bash
python -m pytest tests/ -v
```

The verified automated test suite produced:

**30 passed in 7.72 seconds.**

Testing covered:

- API health and PostgreSQL connectivity
- Table and schema retrieval
- SQL result accuracy and truncation
- Rejection of tested unsafe SQL statements
- Input validation
- Spark job execution
- Load balancing
- Request headers and unique request identifiers
- Dedicated Spark routing
- Sidecar health

The automated load balancing test distributed 20 requests
equally between the two backend instances.

## Failover and Resilience Results

Controlled integration testing demonstrated automatic
backend failure detection and recovery.

| Metric | Baseline | Failure | Recovery |
|---|---:|---:|---:|
| Healthy backends | 2 | 1 | 2 |
| Instance 1 requests | 4 | 10 | 10 |
| Instance 2 requests | 6 | 0 | 10 |
| Successful requests | 10/10 | 10/10 | 20/20 |

All 17 PostgreSQL tables remained accessible during the
sampled backend failure period.

A 45-second convergence allowance was used. Exact
failure detection and recovery times were not measured.

Additional verified results:

- A 2-second delayed request returned HTTP 200.
- A simulated 20-second delay returned HTTP 504 after
  approximately 15 seconds.
- A simulated HTTP 500 generated three additional retries.
- The retry limit and exponential backoff were verified.
- Application health was restored after failure testing.

## Performance Testing

Locust was used to simulate concurrent users accessing
the application through the Envoy gateway.

### Normal Workload

| Metric | Baseline | Moderate | Heavy |
|---|---:|---:|---:|
| Concurrent users | 10 | 25 | 50 |
| Duration | 60s | 120s | 120s |
| Total requests | 575 | 2,895 | 5,854 |
| Failed requests | 0 | 0 | 0 |
| Requests/sec | 9.71 | 24.19 | 48.89 |
| Average latency (ms) | 15.76 | 14.73 | 13.85 |
| P95 latency (ms) | 22 | 21 | 22 |
| P99 latency (ms) | 25 | 29 | 39 |

The normal workload produced 9,324 successful requests
with zero failures.

Throughput increased approximately fivefold between
10 and 50 concurrent users. These tests demonstrate
performance within the selected workload and do not
establish maximum system capacity.

### Rate Limiter Stress Test

| Metric | Result |
|---|---:|
| Concurrent users | 25 |
| Total incoming requests | 11,096 |
| Successful HTTP 200 responses | 5,990 |
| Expected HTTP 429 responses | 5,106 |
| Unexpected failures | 0 |
| Incoming requests/sec | 185.72 |
| Accepted requests/sec | 100.26 |
| Rate-limited percentage | 46.02% |

Envoy counters independently confirmed all 5,106
expected rate-limited responses.

### Combined Verified Benchmark Results

- Total requests: 20,420
- Successful HTTP 200 responses: 15,314
- Expected HTTP 429 responses: 5,106
- Unexpected failures: 0

All four planned benchmark scenarios passed.

## Supporting Evidence

Detailed evidence is included in the repository:

- [Automated testing results](evidence/automated-test-results.txt)
- [Resilience testing report](evidence/resilience-testing.md)
- [Performance testing report](evidence/performance-testing.md)
- [Load balancing evidence](evidence/load-balancing-tests/)
- [Observability evidence](evidence/observability-tests/)
- [Resilience evidence](evidence/resilience-tests/)
- [Access logs](evidence/access-logs/)
- [Cluster statistics](evidence/clusters-output/)
- [Locust performance reports](load/results/)

## Troubleshooting

### Unhealthy Spark Connectivity

If both backend instances report unhealthy Spark
connectivity, verify Spark master and worker status.

During testing, an unregistered Spark worker was
successfully recovered using:

```bash
docker restart project2_spark_worker
```

After the worker registers, verify backend and gateway
health. The original cause of the lost registration
was not independently established.

### Locust Report File Timeouts

File-writing timeouts occurred while generating
Locust reports inside the OneDrive project folder.

The workaround was to generate reports in a local
temporary directory and copy them into the repository
after testing.

OneDrive synchronization was the suspected cause,
but was not independently confirmed.

## Limitations and Future Improvements

The project was evaluated within a local development
environment and is not intended to represent a
production-ready deployment.

Future improvements could include:

- Automated container provisioning
- Centralized logging and monitoring dashboards
- API authentication and authorization
- TLS encryption
- Persistent Spark job state
- Continuous integration and deployment
- Additional performance and capacity testing

## Project Status

Application implementation, integration testing,
resilience testing, observability testing, and
performance testing are complete.

The project successfully demonstrates a distributed
API architecture with Envoy-based traffic management,
automatic recovery, PostgreSQL integration, and
Apache Spark processing.


## Additional Documentation

- [Deployment and Configuration Guide](docs/deployment-guide.md)

- [System Architecture](docs/ARCHITECTURE.md)
- [Envoy Gateway Configuration](docs/ENVOY_GATEWAY.md)
- [Sidecar and Observability](docs/SIDECAR_AND_OBSERVABILITY.md)
- [Troubleshooting Guide](docs/TROUBLESHOOTING.md)

## Automation Scripts

Start the existing configured deployment:

```bash
./scripts/start-all.sh
```

Stop the final project services while preserving
Project 2 infrastructure:

```bash
./scripts/stop-all.sh
```

Run a normal workload benchmark with 10 users,
a spawn rate of 2 users per second, and a
60-second duration:

```bash
./load/run-load-test.sh 10 2 60s
```

The load testing script generates reports in a
temporary local directory before copying them into
load/results/ to avoid cloud file-writing issues.

The scripts passed shell syntax validation.
Their complete execution has not been independently
retested.

