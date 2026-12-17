# Decision history

See the [lesson index](evidence-index.json) for the full set of suggested checks.

## SIVS-029 · Prefer segment checks for drift

**Applies to** long-form generated speech.

**Observation**

The review records local mouth timing drift despite acceptable aggregate measurements.

**Why this matters**

An average can conceal a local error or a lag that changes over time. Measure at joins and across segments. Reserve a global correction for a stable, measured offset.

**Regression check**

Insert opposite offsets in adjacent clips and verify that both are identified even if the overall average is near zero.

## SIVS-030 · Keep prompt changes reviewable

**Applies to** related prompts shared by several features.

**Observation**

Prompts previously spread over several call sites were collected into one module.

**Why this matters**

Inline copies can drift and make evaluation changes difficult to attribute. Give each prompt an owner and a stable version. Keep fixtures next to the contract the prompt must meet.

**Regression check**

Compare each affected output schema and regression fixture before and after a prompt change.

## SIVS-031 · Check configuration before deployment

**Applies to** framework plugins and request middleware.

**Observation**

The adapter exposes configuration problems through the framework’s system checks.

**Why this matters**

Partial middleware configuration can leave an integration inactive until traffic arrives. Use the native preflight when one exists. Differentiate optional configuration from required dependencies.

**Regression check**

Run the preflight with absent, partial and complete configuration. Assert the correct severity and remediation guidance.
