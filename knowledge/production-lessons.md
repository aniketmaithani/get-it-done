# Production lessons

See the [lesson index](evidence-index.json) for the full set of suggested checks.

## SIVS-010 · Detect missing output

**Applies to** pipelines with a known output expectation.

**Observation**

A failure digest groups repeated signatures and checks how many results were saved.

**Why this matters**

A noisy error stream can hide a persistent incident. Successful empty responses can also hide data loss. Measure expected and actual completions alongside errors. Group repetitive alerts by failure class and route critical incidents promptly.

**Regression check**

Replay a repeated failure and an empty success. Verify one grouped incident and a separate missing-output signal with no raw customer payload.

## SIVS-011 · Invalidate changed capabilities

**Applies to** long-lived sessions with dynamic roles or flags.

**Observation**

The tenant feature hook reloads effective flags after configuration changes.

**Why this matters**

A running client may keep the previous feature set after an operator changes access. Invalidate affected views on a configuration event and discard stale responses when switching tenant.

**Regression check**

Change a flag mid-session and switch tenants during an in-flight request. Confirm the UI reflects only the latest tenant.
