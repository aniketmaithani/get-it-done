# Performance lessons

See the [lesson index](evidence-index.json) for the full set of suggested checks.

## SIVS-015 · Measure a consistent cache state

**Applies to** database-backed dashboards.

**Observation**

The query-count test resets the authentication cache before measuring each request.

**Why this matters**

Comparing a cold small request with a warm large one masks growth in query volume. Report cold and warm measurements separately, including middleware. Compare equivalent conditions at multiple cardinalities.

**Regression check**

Measure with small and large fixtures, first cold and then warm. Verify the agreed query and latency budgets in each case.

## SIVS-016 · Bound memory across document pages

**Applies to** large or concurrent document imports.

**Observation**

A regression test checks that the reader releases decoded page objects before loading the next page.

**Why this matters**

Library objects can remain reachable through cycles even after application caches are cleared. Process in bounded units. Profile retained objects and free decoder resources before proceeding. Add collection only if measurement justifies it.

**Regression check**

Feed a multipage fixture with images and cyclic references. Measure peak worker memory as page count increases.

## SIVS-017 · Adapt streaming to observed delivery

**Applies to** applications serving multiple renditions.

**Observation**

The player uses clip arrival time relative to playback duration when choosing rendition quality.

**Why this matters**

A static resolution choice cannot adapt when the connection changes during playback. Use buffer health and recent arrival times. Switch down promptly and recover conservatively.

**Regression check**

Simulate sudden bandwidth loss and recovery. Check stall duration, resolution changes and audio continuity.
