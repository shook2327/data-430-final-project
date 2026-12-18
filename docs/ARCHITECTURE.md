# System Architecture

DATA 430 - Data Engineering Practicum  
Jennifer Shook  
Franklin University - December 2026

## 1. Architecture Overview

The project implements a containerized REST API
architecture that separates application functionality
from traffic management and observability.

Envoy provides an edge gateway and a dedicated sidecar
for each FastAPI backend instance.

Existing PostgreSQL and Spark infrastructure from
Project 2 provides data storage and distributed
processing capabilities.

## 2. High-Level Architecture

```mermaid
flowchart TD
    Client[Client / curl / Locust] -->|HTTP 10000| Gateway[Envoy Gateway]
    Gateway -->|15001| Sidecar1
    Gateway -->|15002| Sidecar2

    subgraph Instance1[Shared Network Namespace 1]
        Sidecar1[Envoy Sidecar 1] -->|127.0.0.1:8000| API1[FastAPI Instance 1]
    end

    subgraph Instance2[Shared Network Namespace 2]
        Sidecar2[Envoy Sidecar 2] -->|127.0.0.1:8001| API2[FastAPI Instance 2]
    end

    API1 --> PostgreSQL[(PostgreSQL)]
    API2 --> PostgreSQL
    API1 --> Spark[Spark Master]
    API2 --> Spark
    Spark --> Worker[Spark Worker]
```

## 3. Component Responsibilities

| Component | Responsibility |
|---|---|
| Envoy Gateway | Client entry point, routing, retries, timeouts, rate limiting, circuit breaking and load balancing |
| Envoy Sidecars | Local application proxying, health monitoring, connection management and access logging |
| FastAPI | REST endpoints, input validation, database queries and Spark job management |
| PostgreSQL | Persistent storage of Project 2 datasets |
| Spark Master | Coordination of distributed processing |
| Spark Worker | Execution of distributed processing tasks |
| Docker | Container isolation and network connectivity |
| Pytest | Automated functional and integration testing |
| Locust | Concurrent workload and rate limiting tests |

## 4. Network Architecture

The project reuses the project2_default Docker network.

The gateway and both sidecars are attached directly
to this network, allowing communication with the
existing database and Spark services.

Each backend shares the network namespace of its
respective sidecar.

Backend instance 1 listens on 127.0.0.1:8000.

Backend instance 2 listens on 127.0.0.1:8001.

Neither backend application port is published to the
host. The gateway communicates with the sidecars
rather than directly with the backend applications.

The host-facing gateway, sidecar, and Envoy admin
ports are bound to the local loopback interface.

## 5. Port Map

| Component | Port | Exposure |
|---|---:|---|
| Envoy Gateway | 10000 | Host loopback |
| Gateway Admin | 9901 | Host loopback |
| Sidecar 1 | 15001 | Host loopback |
| Sidecar 1 Admin | 9902 | Host loopback |
| Backend Instance 1 | 8000 | Shared namespace loopback only |
| Sidecar 2 | 15002 | Host loopback |
| Sidecar 2 Admin | 9903 | Host loopback |
| Backend Instance 2 | 8001 | Shared namespace loopback only |
| PostgreSQL | 5432 | Docker network |
| PostgreSQL Host Mapping | 5434 | Host |
| Spark Master | 7077 | Docker network and host |
| Spark Web UI | 8080 | Docker network |
| Spark Web UI Host Mapping | 8082 | Host |

## 6. Request and Data Flow

```mermaid
sequenceDiagram
    participant C as Client
    participant G as Envoy Gateway
    participant S as Envoy Sidecar
    participant A as FastAPI
    participant D as PostgreSQL

    C->>G: GET /api/tables
    G->>G: Match route and select healthy endpoint
    G->>S: Forward request
    S->>A: Forward to loopback application port
    A->>D: Query available tables
    D-->>A: Return table metadata
    A-->>S: HTTP 200 JSON response
    S-->>G: Response and access log
    G-->>C: Response and access log
```

Both proxies record request activity. The backend
identifier and request ID support correlation across
the system.

Spark job requests use a dedicated gateway cluster.
This allows submission and status requests to reach
the appropriate backend because job state is held
in application memory.

## 7. Why Use a Gateway and Sidecars?

The edge gateway centralizes client-facing traffic
policies and provides a consistent entry point.

A sidecar places traffic management and monitoring
close to each backend instance.

Using both layers provides:

- Separation of application and networking concerns.
- Consistent access logging and observability.
- Backend isolation through loopback binding.
- Independent backend health monitoring.
- Automatic removal and recovery of unhealthy instances.
- Consistent policies as additional instances are added.

The sidecar pattern also introduces tradeoffs.

Each request travels through an additional proxy,
which introduces processing overhead. Each backend
requires an additional container, configuration file,
and monitoring surface.

The project demonstrates how these costs can be
balanced against improved traffic control, isolation,
and observability.

## 8. Technology Selection

Python and FastAPI provide a lightweight framework
for building and validating REST endpoints.

PostgreSQL is reused because the required datasets
already exist from earlier coursework.

Apache Spark provides distributed processing while
allowing the project to reuse the existing cluster.

Envoy was selected for its configurable routing,
resilience, load balancing, logging, and monitoring
capabilities.

Docker provides repeatable container environments
and supports the shared network namespace required
for the sidecar implementation.

## 9. Scope and Limitations

The implementation is a local educational system.

Authentication, authorization, TLS, dynamic Envoy
control planes, Kubernetes, and production hardening
are outside the project scope.

The Envoy admin interfaces are unauthenticated and
must not be exposed publicly.

The application demonstrates the gateway and sidecar
patterns without claiming production-level security,
capacity, or availability.

