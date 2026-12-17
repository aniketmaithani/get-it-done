# Reusable patterns

See the [lesson index](evidence-index.json) for the full set of suggested checks.

## SIVS-027 · Normalise provider responses at the edge

**Applies to** external service integrations.

**Observation**

Tests compare an older flat response with a versioned envelope.

**Why this matters**

A shape change can produce missing fields downstream despite a successful response. Map supported versions into one internal type at the adapter and flag unknown shapes.

**Regression check**

Use paired synthetic fixtures and an unsupported format. Assert equivalent outputs for known versions and an explicit failure otherwise.

## SIVS-028 · Test the published media

**Applies to** generated videos and interactive captures.

**Observation**

The quality script checks timing, dark frames, audio alignment and representative frames from the rendered output.

**Why this matters**

A correct source timeline cannot catch decoder, timing or compositing regressions in the export. Decode the delivered artifact, check timing and inspect transitions. Preserve technical and visual evidence together.

**Regression check**

Introduce a blank transition and an offset audio segment. Confirm both appear in the report.
