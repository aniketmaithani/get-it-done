# Engineering principles

See the [lesson index](evidence-index.json) for the full set of suggested checks.

## SIVS-001 · Block unresolved mandatory checks

**Applies to** approval and release paths.

**Observation**

The planning engine refuses both violated rules and undecided mandatory rules.

**Why this matters**

A missing input can pass a check that only counts explicit violations. Separate evidence missing, check error, violation and pass. Require an explicit pass before a mandatory action.

**Regression check**

Remove an input, force an exception and submit a violating input. Assert that all three block the action.

## SIVS-002 · Prove the side effect

**Applies to** outbound invitations and notifications.

**Observation**

The tests distinguish sending an invitation from changing its status and cover duplicate sends and mail failures.

**Why this matters**

A status-only transition can claim an effect the recipient never received. Record the provider result, keep failures visible and make retries idempotent.

**Regression check**

Use a fake transport to test delivery, failure and duplicate submission. Compare send counts with stored state.
