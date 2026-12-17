# Anti patterns

See the [lesson index](evidence-index.json) for the full set of suggested checks.

## SIVS-008 · Treat missing cache data as unknown

**Applies to** shared client caches.

**Observation**

The client shares requests and retries a failed initial read instead of permanently caching an empty result.

**Why this matters**

Conflating failed reads with valid empty results makes transient outages persist across page views. Keep absence, pending and failed reads distinct. Restrict last-known-good fallback to presentation and keep access checks server-side.

**Regression check**

Fail the first read, recover, then fail a refresh. Check retry and stale indicators and verify no access is granted by stale state.

## SIVS-009 · Avoid unbounded or unfair fan-out

**Applies to** best-effort polling jobs.

**Observation**

A rotating sample replaced a fixed prefix that excluded later queries.

**Why this matters**

Nested options multiply request cost. Always choosing the first entries starves the rest. Budget the fan-out per run and rotate eligible slices. Use a durable cursor if missing a slice is unacceptable.

**Regression check**

Freeze the clock and advance through a full cycle. Check both the per-run cap and eventual coverage.
