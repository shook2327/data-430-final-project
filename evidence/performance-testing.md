
# DATA 430 Final Project - Performance Testing

## 1. Test Environment

- Test date: December 11, 2026 (Central Time)
- Platform: macOS, Intel MacBook Pro
- Python: 3.12.10
- Locust: 2.48.0
- Spark: 3.5.6
- Docker memory allocation: 7.752 GiB
- Gateway: http://localhost:10000
- Backend instances: 2

## 2. Testing Methodology

Locust was used to simulate concurrent users accessing
the DATA 430 Data API through the Envoy gateway.

The normal workload included:

- Health checks: weight 4
- Database table retrieval: weight 3
- Table schema retrieval: weight 2
- Read-only SQL queries: weight 3

Simulated users waited between 0.5 and 1.5 seconds
between requests.

Spark job submission, intentional server failures,
and simulated timeouts were excluded from the normal
workload because they were tested separately.

## 3. Normal Workload Results

| Metric | Baseline | Moderate | Heavy |
|---|---:|---:|---:|
| Concurrent users | 10 | 25 | 50 |
| Spawn rate | 2/s | 5/s | 10/s |
| Duration | 60s | 120s | 120s |
| Total requests | 575 | 2895 | 5854 |
| Failed requests | 0 | 0 | 0 |
| Failure rate | 0% | 0% | 0% |
| Requests/sec | 9.71 | 24.19 | 48.89 |
| Average latency (ms) | 15.76 | 14.73 | 13.85 |
| Median latency (ms) | 16 | 15 | 13 |
| P95 latency (ms) | 22 | 21 | 22 |
| P99 latency (ms) | 25 | 29 | 39 |
| Maximum latency (ms) | 40.39 | 66.69 | 341.71 |
| Locust exit code | 0 | 0 | 0 |

Total successful normal workload requests: 9,324.

All three normal workload tests passed.

Throughput increased approximately fivefold when
concurrent users increased from 10 to 50.

Average response times and 95th percentile latency
remained relatively stable. Maximum latency increased
under the heaviest workload, indicating occasional
slower responses.

These tests did not establish maximum system capacity.

## 4. Rate Limiter Stress Test

A separate Locust script generated rapid health
check requests to exercise Envoy rate limiting.

Configuration:

- Concurrent users: 25
- Spawn rate: 5 users per second
- Duration: 60 seconds
- Wait between requests: 0.1 seconds
- Token bucket capacity: 100
- Tokens replenished: 100 per second

| Metric | Result |
|---|---:|
| Total incoming requests | 11096 |
| Successful HTTP 200 requests | 5990 |
| Expected HTTP 429 responses | 5106 |
| Unexpected failures | 0 |
| Incoming requests/sec | 185.72 |
| Accepted requests/sec | 100.26 |
| Rate-limited requests/sec | 85.46 |
| Rate-limited percentage | 46.02% |
| Average latency (ms) | 27.77 |
| P95 latency (ms) | 53 |
| Locust exit code | 1 |

The Locust exit code of 1 was expected because the
test intentionally recorded HTTP 429 responses as
failures for measurement purposes.

### Envoy Counter Verification

| Counter | Before | After | Change |
|---|---:|---:|---:|
| Evaluated | 10694 | 21791 | 11097 |
| Allowed | 10694 | 16685 | 5991 |
| Rate limited | 0 | 5106 | 5106 |
| Enforced | 0 | 5106 | 5106 |

The additional accepted request is consistent with
a manual health check performed before the test.

The Envoy rate limiter counters exactly matched the
5106 HTTP 429 responses recorded by Locust.

The application returned HTTP 200 after testing.

Result: PASSED

## 5. Resource Utilization

The eight project containers used approximately
1.31 GiB of memory after the heavy workload test,
or approximately 17% of the Docker memory allocation.

This measurement represents a post-test snapshot
and does not establish peak resource utilization.

## 6. Challenges and Resolutions

### OneDrive CSV File-Writing Issue

The first baseline test processed 578 requests with
zero HTTP failures. However, Locust encountered
file-operation timeouts while updating CSV files
inside the OneDrive project directory.

The issue was resolved by generating reports in:

/tmp/data430-load-results

Completed reports were copied into the project
directory after testing.

OneDrive synchronization or cloud file management
was the suspected cause, but was not independently
confirmed.

### Spark Worker Registration Issue

A subsequent baseline attempt returned 570 HTTP 503
responses because both backend instances reported
unhealthy Spark connectivity.

The Spark master received heartbeats from an
unregistered worker.

The issue was resolved by restarting the Spark worker:

docker restart project2_spark_worker

The worker successfully registered with the master,
and both backend instances recovered.

Mac sleep or Docker suspension was a suspected
trigger, but the exact cause was not proven.

The failed run was excluded from the verified
performance benchmark.

Application health was checked before and after
subsequent performance tests.

## 7. Combined Verified Results

Across the four completed benchmark scenarios:

- Total requests: 20,420
- Successful HTTP 200 responses: 15,314
- Expected HTTP 429 responses: 5,106
- Unexpected request failures: 0

All four planned benchmark scenarios passed.

These totals exclude the earlier troubleshooting
runs.

The rate limiter stress test used a different
workload and should not be directly compared with
the normal workload latency measurements.

## 8. Supporting Evidence

Performance reports are stored in load/results/.

Testing scripts:

- load/locustfile.py
- load/locust_rate_limit.py

Envoy evidence:

- evidence/clusters-output/gateway-post-load.txt
- evidence/clusters-output/gateway-stats-post-load.txt
- evidence/clusters-output/rate-limit-final.txt

Each verified scenario includes CSV statistics,
statistics history, failure details, exception
details, and an HTML performance report.

## 9. Conclusion

The application successfully handled up to 50
concurrent users under the selected normal workload
without failed requests.

Envoy demonstrated effective rate limiting under
excessive traffic, with accepted throughput closely
matching the configured token replenishment rate.

The results demonstrate stable performance,
effective traffic management, and successful
application recovery within the tested local
environment.
