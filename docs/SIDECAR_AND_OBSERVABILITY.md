# Sidecar Architecture and Observability

DATA 430 - Data Engineering Practicum  
Jennifer Shook  
Franklin University - December 2026

## 1. Sidecar Design

Each FastAPI backend has a dedicated Envoy sidecar.

The backend and its sidecar share a Docker network
namespace. The backend binds to loopback, requiring
external requests to enter through its sidecar.

| Instance | Sidecar Listener | Admin | Backend |
|---|---:|---:|---:|
| Instance 1 | 15001 | 9902 | 8000 |
| Instance 2 | 15002 | 9903 | 8001 |

The sidecars provide a consistent location for local
health checks, request forwarding, connection
management, access logging, and monitoring.

## 2. Sidecar Configuration

Each sidecar accepts HTTP traffic and forwards
requests to its local_app cluster.

The local application is addressed through loopback.

Standard requests use a 30-second sidecar timeout.
Spark requests use a 120-second timeout.

The longer standard sidecar timeout allows the
gateway's 15-second timeout to govern the overall
standard request policy.

Sidecar circuit breaker settings include:

- Maximum connections: 50
- Maximum pending requests: 25
- Maximum active requests: 100

Sidecar health check settings include:

- Path: /health
- Timeout: 1 second
- Interval: 5 seconds
- Unhealthy threshold: 3
- Healthy threshold: 2

## 3. Sidecar Isolation

The project uses four verification techniques to
demonstrate the sidecar pattern:

1. Send requests through the gateway and sidecar.
2. Send diagnostic requests directly through a sidecar.
3. Verify that direct external connections to the
   application ports fail.
4. Stop a backend while leaving its sidecar active,
   then observe health checking and failure behavior.

Supporting evidence is stored under:

- ../evidence/sidecar-tests/
- ../evidence/load-balancing-tests/

In the final two-instance architecture, the gateway
can continue serving regular traffic through the
remaining healthy instance when one backend fails.

## 4. Envoy Administration Interfaces

| Proxy | Admin Interface |
|---|---|
| Gateway | http://localhost:9901 |
| Sidecar 1 | http://localhost:9902 |
| Sidecar 2 | http://localhost:9903 |

Each proxy exposes the following endpoints:

| Endpoint | Purpose |
|---|---|
| /server_info | Version, uptime and process state |
| /listeners | Listener addresses and ports |
| /clusters | Upstream connectivity and health |
| /stats | Internal operational counters |
| /stats?filter=upstream_rq | Upstream request statistics |
| /config_dump | Running configuration inspection |
| /stats/prometheus | Prometheus-compatible metrics |

Outputs were captured for all three proxies on
December 18, 2026, and are available in:

../evidence/final-documentation/

The admin interfaces have no authentication and
must never be exposed publicly.

## 5. Important Statistics Counters

| Counter | Interpretation |
|---|---|
| upstream_rq_total | Requests sent to an upstream |
| upstream_rq_200 | Successful upstream HTTP 200 responses |
| upstream_rq_retry | Additional upstream retry attempts |
| upstream_rq_pending_overflow | Requests rejected due to pending capacity limits |
| upstream_rq_timeout | Requests that exceeded upstream timeouts |
| health_check.failure | Failed active health checks |
| downstream_rq_total | Incoming requests handled by a proxy |
| downstream_rq_2xx | Successful incoming request responses |
| rate_limited | Requests rejected by the rate limiter |

Counter prefixes identify the proxy, listener,
cluster, or filter responsible for each measurement.

## 6. End-to-End Traffic Walkthrough

On December 18, 2026, a request was issued through
the gateway:

```bash
curl http://localhost:10000/api/tables
```

The request returned HTTP 200 and information about
17 PostgreSQL tables.

The gateway selected backend instance 2.

Request ID:

5521396a-e352-45c3-8c21-6415a733b79a

### Actual Gateway Access Log

```json
{"response_flags":"-","method":"GET","protocol":"HTTP/1.1","request_id":"5521396a-e352-45c3-8c21-6415a733b79a","upstream_host":"172.19.0.6:15002","backend_instance":"instance-2","start_time":"2026-12-18T18:34:46.921Z","path":"/api/tables","upstream_cluster":"backend_cluster","duration_ms":6,"response_code":200}
```

### Actual Sidecar 2 Access Log

```json
{"sidecar":"instance-2","upstream_host":"127.0.0.1:8001","path":"/api/tables","duration_ms":6,"start_time":"2026-12-18T18:34:46.922Z","response_code":200,"request_id":"5521396a-e352-45c3-8c21-6415a733b79a","upstream_cluster":"local_app","response_flags":"-","method":"GET","backend_instance":"instance-2"}
```

### Request Sequence

1. The client sends GET /api/tables to port 10000.
2. The gateway matches the backend_cluster route.
3. The gateway selects sidecar 2 at port 15002.
4. Sidecar 2 forwards the request to 127.0.0.1:8001.
5. FastAPI retrieves table metadata from PostgreSQL.
6. The response passes through the sidecar and gateway.
7. Both proxies record the same request identifier.

### Measured Counter Changes

| Counter | Before | After | Change |
|---|---:|---:|---:|
| Gateway backend_cluster upstream_rq_total | 8 | 9 | +1 |
| Gateway backend_cluster upstream_rq_200 | 8 | 9 | +1 |
| Gateway edge_http downstream_rq_total | 8 | 9 | +1 |
| Sidecar 2 local_app upstream_rq_total | 314 | 315 | +1 |
| Sidecar 2 local_app upstream_rq_200 | 314 | 315 | +1 |
| Sidecar 2 inbound_http downstream_rq_total | 314 | 315 | +1 |

Sidecar 1 application request counters did not
increase during the traced request.

Admin request counters increased because the
statistics endpoints were queried during measurement.
Those counters are separate from application traffic.

### Timing Interpretation

The gateway recorded a duration of 6 milliseconds.

Sidecar 2 also recorded a duration of 6 milliseconds.

The measurements are cumulative and must not be
added together. The gateway timing includes the
sidecar and upstream application processing.

The proxy timings do not isolate the standalone
PostgreSQL query execution time.

A separate successful request captured earlier
recorded 47 milliseconds at the gateway and
46 milliseconds at sidecar 2.

Individual request measurements do not establish
average sidecar overhead.

## 7. Comparing Gateway and Sidecar Statistics

An earlier controlled traffic experiment captured:

| Metric Change | Gateway | Sidecar |
|---|---:|---:|
| Total downstream requests | +10 | +13 |
| Successful 2xx responses | +6 | +9 |
| Client-error 4xx responses | +2 | +2 |
| Server-error 5xx responses | +2 | +2 |

The sidecar recorded three additional successful
requests in this measurement window.

Gateway and sidecar totals can differ because of
health checks, retries, direct diagnostic requests,
and requests rejected before reaching an upstream.

The measurement did not independently attribute
each of the three extra requests to a specific cause.

## 8. Prometheus Metrics

Raw Prometheus-compatible metrics were collected
from the gateway and both sidecars.

Example:

```bash
curl http://localhost:9901/stats/prometheus
curl http://localhost:9902/stats/prometheus
curl http://localhost:9903/stats/prometheus
```

These outputs contain operational statistics that
could be collected by an external monitoring system.

A separate Prometheus server was not required for
the raw metrics collection.

## 9. Evidence

The following files contain supporting documentation:

- ../evidence/final-documentation/request-trace.txt
- ../evidence/final-documentation/counter-trace-logs.txt
- ../evidence/final-documentation/counter-trace-results.txt
- ../evidence/observability-tests/metrics_comparison.txt
- ../evidence/sidecar-tests/
- ../evidence/access-logs/
- ../evidence/load-balancing-tests/

