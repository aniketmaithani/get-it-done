# Adapting the starters

Use these checks alongside the application's own acceptance tests. Record the requirement ID, build revision, command, outcome, timestamp, owner and artefact for each check. A passing fixture only verifies the component under test.

* [Operations](../observability/README.md) includes a local dashboard, alerts and tracing hook.
* [Event catalogue](../analytics/README.md) defines the telemetry boundary.
* [Experiments](../experiments/README.md) covers exposure, guardrails and cleanup.
* [Security review](security.md) and [interface review](ux.md) define evidence for product-specific gates.
* [AI evaluation](ai.md) compares a reference set against observed results.

## Capacity worksheet

Run `python3 templates/capacity.py --demo` to see the six scale scenarios. Save the **assumptions object alone** to a JSON file and replace the examples with workload measurements. Then run `python3 templates/capacity.py --input workload.json`.

The estimate multiplies peak concurrent users by actions per second and requests per action. Benchmark sustainable throughput at the application's latency target. Set GPU seconds per request to zero for CPU-only services. For a mixed workload multiply GPU seconds per inference by the share of requests invoking that path, adjusting for observed batching. A whole GPU is assumed per active allocation.

This estimates peak compute per hour under linear scaling. Validate database and cache bottlenecks, queuing, baseline replicas, failover spare capacity, API quotas, storage growth and CDN egress separately. Measure before scaling or purchasing capacity.
