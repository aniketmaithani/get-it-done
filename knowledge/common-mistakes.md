# Common mistakes

See the [lesson index](evidence-index.json) for the full set of suggested checks.

## SIVS-005 · Repair history when fixing a write path

**Applies to** persisted projections and derived statuses.

**Observation**

A migration resets stale planning status after records move between dates.

**Why this matters**

Changing a grouping key can invalidate a stored status derived from the old group. Identify dependent fields on updates and include an idempotent repair for existing rows.

**Regression check**

Import the same item twice under different dates. Run the repair twice and confirm unrelated rows are unchanged.

## SIVS-006 · Isolate more than the database

**Applies to** concurrent test runners with caches or queues.

**Observation**

Parallel tests isolate queue keys per worker in addition to using isolated caches.

**Why this matters**

A worker can clear another worker’s shared queue or claims even when their databases differ. Namespace worker keys and constrain cleanup to that namespace. Use an isolated test backend.

**Regression check**

Start two workers. Clear one worker’s data and assert the other still holds its claims.

## SIVS-007 · Check the provider’s supported options

**Applies to** provider adapters with optional filters.

**Observation**

Regression tests restrict language parameters to the provider’s published set.

**Why this matters**

A valid local selection can be invalid for one particular endpoint. Translate local values through an explicit capability table. Reject or omit unsupported optional parameters and record why.

**Regression check**

Pass supported and unsupported examples through the adapter. Assert the exact outbound parameters and visible error handling.
