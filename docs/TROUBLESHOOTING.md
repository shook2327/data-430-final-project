# Troubleshooting and Failure Diagnosis

DATA 430 - Data Engineering Practicum  
Jennifer Shook  
Franklin University - December 2026

## 1. Troubleshooting Methodology

Failures were investigated systematically across
the application and proxy layers.

The general diagnostic sequence was:

1. Verify container status.
2. Check application dependency health.
3. Test the sidecars independently.
4. Test the gateway.
5. Inspect Envoy cluster health.
6. Examine request statistics and access logs.
7. Correlate responses using request identifiers.
8. Confirm normal behavior after recovery.

## 2. Backend Outage and Connection Failure

During the initial single-backend deployment,
backend instance 1 was intentionally stopped
while its Envoy sidecar and gateway remained running.

Both gateway and sidecar requests returned
HTTP 503 Service Unavailable.

The response indicated that the upstream
connection had been refused.

The gateway cluster reported:

```text
backend_cluster::172.19.0.5:15001::health_flags::/failed_active_hc
```

The sidecar cluster reported:

```text
local_app::127.0.0.1:8000::health_flags::/failed_active_hc
```

Restarting the backend restored service.

The later dual-instance deployment demonstrated
that normal traffic could continue through the
remaining healthy backend during an outage.

Evidence:

../evidence/sidecar-tests/during_outage.txt

## 3. Backend Isolation Verification

Direct connection attempts to backend instance 2
were rejected from both the host and another
Docker container.

Both connection attempts returned curl exit code 7.

A request through the sidecar returned HTTP 200.

This confirmed that the backend application was
not directly exposed and that the sidecar provided
the required application access path.

Evidence:

../evidence/load-balancing-tests/instance_2_isolation_verified.txt

## 4. Spark Worker Registration Failure

During environment verification in December,
both backend instances reported unhealthy Spark
connectivity while PostgreSQL remained healthy.

The gateway returned HTTP 503 because no healthy
backend was available.

Spark master logs showed heartbeats arriving
from an unregistered Spark worker.

Resolution:

```bash
docker restart project2_spark_worker
```

After the worker registered with the master,
both backend instances became healthy and
Envoy automatically restored normal routing.

No application code changes were necessary.

Mac sleep or Docker suspension was a suspected
trigger, but the exact cause was not established.

Evidence:

../evidence/resilience-testing.md
../evidence/observability-tests/spark_worker_issue.txt
../evidence/observability-tests/spark_worker_recovery.txt

## 5. Retry Limit Exhaustion

A simulated HTTP 503 tested automatic gateway
retry behavior.

The gateway made four total upstream attempts:
one initial attempt and three additional retries.

The final response was HTTP 503, and the gateway
recorded response flag URX.

Retry counters increased by three.

The application remained healthy after testing.

## 6. Request Timeout

A simulated request with a duration of 20 seconds
exceeded the gateway's 15-second overall timeout.

The gateway returned HTTP 504 after approximately
15 seconds.

Response flag UT and timeout counters confirmed
that the proxy enforced its configured policy.

A normal 2-second delayed request completed
successfully.

## 7. Circuit Breaker Overflow

Circuit breaker thresholds were temporarily reduced
to produce observable upstream capacity limits.

Of 12 concurrent requests, seven were rejected
with HTTP 503.

The gateway recorded response flag UO.

Pending request and connection overflow counters
confirmed circuit breaker enforcement.

The intended configuration was restored after
testing.

## 8. Rate Limiting

A temporary reduced token bucket demonstrated
that requests exceeding available tokens were
rejected with HTTP 429 and response flag RL.

The final configuration was restored to a token
bucket capacity of 100 and a replenishment rate
of 100 tokens per second.

A later Locust stress test generated 5,106 expected
HTTP 429 responses.

The matching Envoy counters demonstrated correct
rate limiter enforcement.

## 9. No Matching Route

A temporary restricted gateway configuration was
used to demonstrate response flag NR.

The test confirmed that a request without a
matching route could be distinguished from
application-generated errors.

The original catch-all routing configuration
was restored afterward.

## 10. Response Flag Reference

| Flag | Meaning | Diagnostic Approach |
|---|---|---|
| - | No response flag | Inspect normal response and latency |
| UF | Upstream connection failure | Check application listener and connectivity |
| UH | No healthy upstream | Inspect active health checks and clusters |
| URX | Retry limit exceeded | Review retry counters and upstream responses |
| UT | Upstream request timeout | Compare response duration and timeout policies |
| UO | Upstream overflow | Inspect circuit breaker counters |
| RL | Local rate limiting | Check token bucket and rate limiter counters |
| NR | No matching route | Inspect route matching and active configuration |

## 11. OneDrive File-Writing Timeouts

During Locust performance testing, CSV file-writing
operations experienced timeouts inside the OneDrive
project directory.

The workaround was to generate reports in a local
temporary folder and copy the completed output into
the repository.

Temporary output directory:

/tmp/data430-load-results

A similar file-writing timeout occurred while saving
a final request trace on December 18. Both matching
access log lines were displayed successfully in
the terminal.

Writing to a temporary local file is the preferred
workaround before copying completed evidence.

OneDrive synchronization was suspected but was not
independently established as the root cause.

## 12. Docker Desktop Restart

On December 18, 2026, Docker Desktop required a
computer restart.

All existing project containers were still present
but stopped.

The infrastructure was restarted in dependency order:

1. PostgreSQL and Spark master
2. Spark worker
3. Envoy sidecars
4. FastAPI backend instances
5. Envoy gateway

All eight required containers returned to service.

Both backend health endpoints reported successful
PostgreSQL and Spark connectivity.

The gateway returned HTTP 200 and successfully
distributed requests between both backends.

No container rebuild or application modifications
were required.

## 13. Useful Diagnostic Commands

```bash
docker ps -a
docker logs final_gateway
docker logs final_sidecar_1
docker logs final_sidecar_2
curl http://localhost:10000/health
curl http://localhost:15001/health
curl http://localhost:15002/health
curl http://localhost:9901/clusters
curl http://localhost:9901/stats
```

## 14. Lessons from Troubleshooting

The project demonstrated that a failed request
does not necessarily indicate an application
code defect.

The failure may originate from dependency health,
network configuration, proxy routing, connection
limits, rate limiting, or timeout enforcement.

Examining each layer independently made it possible
to identify failures and verify recovery without
unnecessary changes to working components.

