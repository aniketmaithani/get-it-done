# Security lessons

See the [lesson index](evidence-index.json) for the full set of suggested checks.

## SIVS-012 · Check the permission before retrieval

**Applies to** feature flags protecting private data.

**Observation**

The branch moved feature checks before resource lookup on several assessment endpoints.

**Why this matters**

Looking up a record first can expose different outcomes to a disabled role. Enforce role and feature prerequisites on each API entry point. Scope downstream lookups to the authorised set.

**Regression check**

Use eligible and ineligible roles with present and absent IDs. Verify equivalent denial for ineligible callers and no data read.

## SIVS-013 · Expire old grants too

**Applies to** time-limited sharing.

**Observation**

Existing share links without an expiry received deadlines and audit records in a migration.

**Why this matters**

A safer default for newly created links leaves old grants active. Agree a bounded migration policy for legacy grants, record changes and enforce expiry and revocation on every read.

**Regression check**

Freeze time before and after expiry and revoke an otherwise valid link. Check old and new grants and audit events.

## SIVS-014 · Keep ownership transferable

**Applies to** resources managed only by their owner.

**Observation**

Private project ownership is restricted to a single eligible actor.

**Why this matters**

Assigning an inactive or read-only owner can strand the resource. Validate the successor and the membership invariant in the same transaction. Guard deactivation as well as transfer.

**Regression check**

Test concurrent transfer, deactivation and transfer to a read-only account. Verify exactly one eligible owner remains.
