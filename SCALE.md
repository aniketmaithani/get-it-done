# Capacity and cost decisions

Start with `./sivs scale`. Copy only the assumptions object from reports/capacity.json into workload.json. Replace hypothetical inputs with observed values. Run `./sivs scale --input workload.json`. Keep separate files for normal, surge and failure scenarios.

The calculator models 100, 1,000, 10,000, 100,000, 1 million and 10 million registered users. Each scenario derives active users, peak concurrency, requests per second, compute replicas, GPUs and estimated peak hourly compute cost. This is a planning model. It does not benchmark a service.

1. Measure the critical read, write and background paths using synthetic records with realistic size and tenant skew. Choose a latency objective, error limit and acceptable queue age. Record workload mix, runtime, concurrency and tail latency.
2. Supply sustainable requests per replica at the objective, utilization headroom and current unit rates. Set GPU seconds per request to zero when unused. Model database capacity, storage, network, model tokens, redundancy and staff costs separately.
3. Test peak load, dependency timeout, worker loss and recovery. Compare queue age, retries, connection saturation, cache hit rate and cost per successful action. Record observed limits and the first failing resource.
4. Address the limiting resource. Index a measured slow query, bound concurrent work, queue long operations and add idempotency before retries. Only split or shard when a measured constraint justifies its operating cost.
5. Before rollout specify an owner, a rollback threshold, a traffic cap and a recovery test. Keep experiments disabled until consent, sample size, exposure and guardrails are verified.

See [capacity inputs](templates/README.md) and [operational signals](observability/README.md).
