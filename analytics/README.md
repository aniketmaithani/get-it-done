# Product event contract

The versioned allowlist in `catalog.json` accepts exact event names, properties and values. Add categories through review and update downstream consumers before changing the schema. Do not register IDs, URLs, free text, documents, prompts or credentials. Validate consent scope and withdrawal before each event.

```python
from analytics import Events
events = Events()
events.record("activated", channel="web", consent=True)  # synthetic opt-in
print(events.snapshot())
```

| Question | Instrumentation |
|---|---|
| Who starts and finishes setup? | Record onboarding_started on deliberate entry, activated on first successful value, converted on confirmed completion |
| Which features matter? | Record feature_used on successful outcomes, excluding retries |
| Who returns? | Compute a coarse returned cohort in the authorised business system before submitting the event |
| Which experience was seen? | Record experiment_exposed only when visible, then experiment_converted on the predefined outcome |

This counter reports aggregate events, not unique people. Deduplicate at the application boundary with transactional event IDs. To measure drop-off or retention, compute unique eligible counts in the same cohort and time window, report unknown consent coverage, suppress small groups and agree retention with the data owner. Never infer conversion from unmatched totals.
