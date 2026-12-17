# Architecture patterns

See the [lesson index](evidence-index.json) for the full set of suggested checks.

## SIVS-003 · Put transitions in one place

**Applies to** workflows with multiple writers.

**Observation**

A shared transition definition records allowed states while preserving values already in storage and APIs.

**Why this matters**

Branching on strings in multiple services lets callers disagree on terminal states. Declare legal edges once. Validate commands against the current state and preserve the existing wire values.

**Regression check**

Exercise every legal edge, reject terminal exits and round-trip a record from the prior schema.

## SIVS-004 · Keep the ledger and balance together

**Applies to** applications with manual balance adjustments.

**Observation**

Operator changes use a shared ledger adjustment service.

**Why this matters**

Separate balance edits and audit inserts can disagree after partial failure. Update both records atomically and preserve the actor, reason and idempotency key.

**Regression check**

Interrupt a transaction between writes and repeat the request. Confirm one adjustment and a reconciled balance.
