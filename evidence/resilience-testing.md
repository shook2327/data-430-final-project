
# DATA 430 Final Project - Resilience Testing

## Test Information

- Test date: December 11, 2026 (Central Time)
- Gateway: http://localhost:10000
- Backend instances: instance-1 and instance-2
- Testing method: Controlled manual integration testing

## 1. Load Balancing and Failover

| Metric | Baseline | Failure | Recovery |
|---|---:|---:|---:|
| Healthy backends | 2 | 1 | 2 |
| Instance 1 requests | 4 | 10 | 10 |
| Instance 2 requests | 6 | 0 | 10 |
| Successful requests | 10/10 | 10/10 | 20/20 |

Backend instance 2 was intentionally stopped while
its Envoy sidecar remained running.

The gateway detected the failed upstream through
active health checks and redirected regular traffic
to instance 1.

All 17 PostgreSQL tables remained accessible during
the sampled failure period.

After backend instance 2 was restarted, Envoy
automatically restored it to the load balancing pool.

A 45-second convergence allowance was used for
failure detection and recovery. Exact transition
times were not measured.

Result: PASSED

## 2. Gateway Timeout Enforcement

Configured settings:

- Overall gateway timeout: 15 seconds
- Per-attempt timeout: 5 seconds
- Maximum retries: 3
- Standard sidecar timeout: 30 seconds

| Test | HTTP Status | Response Time |
|---|---:|---:|
| Normal 2-second delay | 200 | 2.013195 seconds |
| Simulated 20-second delay | 504 | 15.007850 seconds |

Observed Envoy counter changes:

- Per-attempt timeouts: +2
- Automatic retries: +2
- Exponential backoffs: +2
- Overall request timeouts: +1

The gateway enforced its overall request timeout
and returned HTTP 504 as expected.

Application health remained successful after testing.

Result: PASSED

## 3. HTTP 500 Retry Behavior

A simulated HTTP 500 response was generated using:

GET /api/fail?code=500

Observed results:

- Final HTTP status: 500
- Response time: 0.108390 seconds
- Original request: 1
- Additional retries: 3
- Total attempts: 4

| Counter | Before | After |
|---|---:|---:|
| Automatic retries | 2 | 5 |
| Exponential backoffs | 2 | 5 |
| Retry limit exceeded | 0 | 1 |
| Overall request timeouts | 1 | 1 |
| Retry overflow | 0 | 0 |

Envoy exhausted its configured retry allowance
before returning the simulated HTTP 500 response.

Application health remained successful after testing.

Result: PASSED

## 4. Environment Recovery

During initial environment verification, both
backend instances reported unhealthy Spark status.

Spark master logs showed heartbeats from an
unregistered Spark worker.

The issue was resolved by restarting only the
Spark worker:

docker restart project2_spark_worker

The worker successfully registered with the master,
both backend instances became healthy, and Envoy
automatically resumed normal routing.

No application code or configuration changes were
required.

The original cause of the lost worker registration
was not established.

## 5. Conclusion

The controlled tests demonstrated:

- Automatic backend failure detection
- Failover after health check convergence
- Automatic backend recovery
- Restored load balancing
- Gateway timeout enforcement
- Automatic retries
- Exponential retry backoff
- Retry limit enforcement

All controlled resilience tests passed.
