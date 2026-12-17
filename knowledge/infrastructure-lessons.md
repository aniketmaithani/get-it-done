# Infrastructure lessons

See the [lesson index](evidence-index.json) for the full set of suggested checks.

## SIVS-021 · Give temporary compute an external deadline

**Applies to** disposable gpu or preview infrastructure.

**Observation**

Lease tests cover ownership, duplicate names, failed expiry setup and confirmed removal.

**Why this matters**

An interrupted worker cannot reliably clean up its own paid resources. After explicit spending approval, bind a lease to a unique provider ID and an independent deadline. Verify ownership before cleanup and confirm absence afterward.

**Regression check**

Simulate an interrupted worker, changed owner and failed deadline installation with a fake provider. Verify unrelated resources survive.

## SIVS-022 · Validate before taking the deployment lock

**Applies to** deployment jobs accepting a revision.

**Observation**

The deploy script validates the requested revision before waiting on its shared lock.

**Why this matters**

Invalid input can consume release capacity while waiting behind valid work. Validate the revision format first. Check the authorised source and exact revision again under the lock before acting.

**Regression check**

Hold a disposable lock, submit malformed input and verify immediate rejection without network access or mutation.

## SIVS-023 · Recover abandoned work

**Applies to** interactive work with a limited resource pool.

**Observation**

The lifecycle design adds client ownership, heartbeat expiry and cancellation when the final viewer leaves.

**Why this matters**

Closing the browser stopped local polling while the server still held the admission slot. Separate cancellation from deletion. Expire abandoned leases, honour other active viewers and release capacity after cleanup.

**Regression check**

Disconnect one of two clients and then both. Confirm only the orphan is cancelled and completed work remains available.
