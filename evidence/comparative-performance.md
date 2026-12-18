# Comparative Performance Testing

Test date: December 18, 2026

## Methodology

Three configurations were evaluated using the same
normal Locust workload:

- 10 concurrent users
- Spawn rate of 2 users per second
- Duration of 60 seconds

Configurations:

1. Two backend instances with Envoy sidecars.
2. One healthy backend instance with an Envoy sidecar.
3. One temporary backend accessed directly through
   a temporary Envoy gateway, without a sidecar.

The third configuration used a separate benchmark
backend and gateway while preserving the original
project configuration.

## Results

| Metric | Two Backends | One Backend | Without Sidecar |
|---|---:|---:|---:|
| Requests | 564 | 577 | 571 |
| Failed requests | 0 | 0 | 0 |
| Requests/sec | 9.62 | 9.73 | 9.65 |
| Average latency (ms) | 14.07 | 14.55 | 14.63 |
| Median latency (ms) | 12 | 15 | 15 |
| P95 latency (ms) | 21 | 21 | 21 |
| P99 latency (ms) | 54 | 28 | 25 |
| Maximum latency (ms) | 105.25 | 45.51 | 33.11 |

## Interpretation

All three configurations successfully handled the
selected workload without request failures.

The two-backend configuration demonstrated slightly
lower median latency, but the experiment did not
establish a meaningful throughput advantage at
10 concurrent users.

Average latency was similar with and without the
sidecar, and P95 latency was identical.

The results support the use of sidecars for isolation,
traffic management, and observability without a
measurable adverse average latency effect in this
specific experiment.

Only one short trial was conducted per configuration.
The temporary direct-routing deployment also used
a separate application process.

The experiment does not establish maximum system
capacity or general sidecar performance overhead.

## Supporting Evidence

- Two backends: ../load/results/data430-load-s8Di8R/
- One backend: ../load/results/data430-load-gilp1l/
- Without sidecar: ../load/results/sidecar_bypass_comparison/
- Temporary configuration:
  final-documentation/gateway-direct-benchmark.yaml

## Environment Restoration

The temporarily stopped backend was restarted and
returned to healthy status.

Both temporary benchmark containers were removed.

All eight original project containers were running
after the comparative tests.

The original gateway returned a healthy response
with successful PostgreSQL and Spark connectivity.

