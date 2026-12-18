# Envoy API Gateway Configuration

DATA 430 - Data Engineering Practicum  
Jennifer Shook  
Franklin University - December 2026

## 1. Gateway Responsibilities

The Envoy gateway provides the client-facing entry
point on port 10000 and exposes its administration
interface on port 9901.

Its responsibilities include:

- Path-based routing
- Active health checking
- Load balancing
- Automatic retries
- Request timeouts
- Circuit breaking
- Local rate limiting
- Access logging and request tracing

Configuration source: ../envoy/gateway.yaml

## 2. Listener and HTTP Connection Manager

The edge_listener accepts HTTP traffic on port 10000.

The HTTP connection manager handles HTTP requests,
applies routing rules, invokes configured HTTP
filters, and records access logs.

The edge_http statistics prefix identifies gateway
HTTP statistics.

## 3. Routing

| Request Path | Cluster | Timeout | Automatic Retries |
|---|---|---:|---|
| /api/spark/jobs | spark_cluster | 120s | Disabled |
| All other paths | backend_cluster | 15s | Up to 3 |

Spark routes appear before the general catch-all
route so that matching requests use the dedicated
Spark cluster.

## 4. Upstream Clusters

The backend_cluster uses STRICT_DNS discovery and
ROUND_ROBIN load balancing.

Configured upstream endpoints:

- final_sidecar_1:15001
- final_sidecar_2:15002

The spark_cluster routes Spark requests through
final_sidecar_1:15001.

Both clusters use a 2-second connection timeout.

Dedicated Spark routing keeps submissions and status
requests on the same backend because Spark job
records are stored in application memory.

A limitation of this approach is that Spark requests
depend on instance 1 being available. Regular API
traffic can fail over between both instances.

## 5. Active Health Checking

| Setting | Value |
|---|---:|
| Health check path | /health |
| Health check timeout | 2s |
| Health check interval | 5s |
| Unhealthy threshold | 3 |
| Healthy threshold | 2 |
| Healthy panic threshold | 0 |

Health checks evaluate the backend through its
sidecar.

An unhealthy endpoint is removed from normal
healthy-host selection. After successful health
checks, the endpoint is returned to service.

A zero healthy panic threshold prevents routing
to unhealthy hosts through panic-mode selection.

Controlled failover testing confirmed that normal
requests continued through instance 1 after
instance 2 stopped.

## 6. Retries and Timeouts

Standard requests use:

- Overall request timeout: 15 seconds
- Per-attempt timeout: 5 seconds
- Maximum additional retries: 3
- Retry conditions: 5xx, reset, connect-failure

The overall timeout limits the complete retry
sequence, not just an individual upstream attempt.

Testing produced the following results:

| Scenario | Result |
|---|---|
| 2-second simulated delay | HTTP 200 |
| 7-second simulated delay | HTTP 504 |
| 20-second simulated delay | HTTP 504 |
| Simulated HTTP 503 | 4 total attempts |
| Simulated HTTP 500 | 4 total attempts |

Exponential backoff and retry limit counters
confirmed the automatic retry behavior.

## 7. Circuit Breakers

Final configured circuit breaker thresholds:

| Threshold | Value |
|---|---:|
| Maximum connections | 100 |
| Maximum pending requests | 50 |
| Maximum active requests | 200 |
| Maximum concurrent retries | 3 |

Circuit breakers prevent unlimited upstream
connections, requests, and retries.

During controlled testing, the thresholds were
temporarily reduced to make overflow observable.

With 12 concurrent requests:

- 5 requests succeeded.
- 7 requests were rejected.
- Pending request overflow increased by 7.
- Connection overflow increased by 3.
- Rejected requests returned HTTP 503.
- Access logs recorded the UO response flag.

The intended final thresholds were restored after
the experiment.

## 8. Local Rate Limiting

The local rate limiting filter executes before the
router filter.

Final token bucket configuration:

- Maximum tokens: 100
- Tokens per refill: 100
- Refill interval: 1 second
- Filter enabled: 100 percent
- Filter enforced: 100 percent

Requests arriving when no token is available are
rejected with HTTP 429.

Stress testing produced 5,106 expected HTTP 429
responses. Envoy counters recorded exactly 5,106
rate-limited and enforced requests.

Accepted throughput was approximately 100.26
requests per second during the stress test.

## 9. Access Logging

Gateway access logs are written to stdout in JSON
format.

Important fields include:

- start_time
- method
- path
- response_code
- response_flags
- duration_ms
- upstream_host
- upstream_cluster
- request_id
- backend_instance

These fields help distinguish application errors
from proxy-generated failures and correlate traffic
across multiple services.

## 10. Required Documentation Questions

### Why does the Spark route have a different timeout,
and why is it excluded from retries?

Spark operations may take longer than regular
database requests. The 120-second timeout allows
additional processing time.

A Spark submission creates application state and
initiates a job. Automatically retrying a submission
could create duplicate jobs.

The dedicated Spark route therefore has no
automatic retry policy. Its submission and status
requests are directed to the same backend instance.

### What do UF, URX, and NR mean?

| Flag | Meaning | Demonstration |
|---|---|---|
| UF | Upstream connection failure | Observed during upstream failure testing |
| URX | Upstream retry limit exceeded | Generated using simulated HTTP 503 responses |
| NR | No matching route | Generated using a temporary restricted route configuration |

The normal catch-all routing configuration was
restored after the NR test.

Other observed response flags included:

- UT: upstream request timeout
- UO: upstream overflow
- RL: locally rate limited

### What happens when max_pending_requests is reached?

Requests already queued may proceed when upstream
capacity becomes available, subject to their
configured timeouts.

Additional requests that cannot be queued are
rejected rather than allowing the queue to grow
without limit.

In the controlled circuit breaker test, rejected
requests returned HTTP 503 with response flag UO.

The recorded overflow counters demonstrated that
the proxy enforced its configured capacity limits.

## 11. Administration and Security

The gateway administration interface provides
cluster health, statistics, configuration inspection,
listener inspection, and Prometheus-compatible
metrics.

Its host port is bound to 127.0.0.1 in this
deployment.

The admin interface is unauthenticated and must
not be exposed publicly.

## 12. Supporting Evidence

- ../evidence/resilience-tests/resilience_summary.txt
- ../evidence/resilience-testing.md
- ../evidence/performance-testing.md
- ../evidence/load-balancing-tests/
- ../evidence/access-logs/
- ../evidence/clusters-output/

