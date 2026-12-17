# Controlled rollout

One hypothesis is that shortening setup improves seven-day activation without increasing error rates. Before rollout, record the owner, versioned name, eligible population, randomisation unit, assignment key reference, consent scope, exposure trigger, primary endpoint, horizon, expected baseline, minimum effect, guardrails, expiry date and cleanup owner.

```python
from experiments import arm_size, assign, evaluate

target = arm_size(.10, .02)
arm = assign("onboarding_v1", opaque_subject, key=server_key,
             enabled=experiment_active, consent=opt_in, rollout=10)
if arm and actually_seen:
    events.record("experiment_exposed", experiment="onboarding_v1", arm=arm, consent=opt_in)
# At the fixed analysis deadline, pass unique conversions and exposures per arm.
decision = evaluate((400,4000), (550,4000), target=target, guardrail_ok=True)
```

Use the same server-held random key of at least 32 bytes across replicas and restarts. Use opaque subjects and never log the input. Increase rollout from 1% to 10% to 50% to 100% after reviewing each stage. Keep the split and key stable. For a plain feature rollout use `split=100`. Excluded subjects receive the default experience. Disabling takes precedence. Evaluation and assignment never grant permissions.

The built-in analysis uses a two-sided pooled z-test for independent binary outcomes and equal-arm planning. A two-point absolute lift is 0.02. For repeated looks, cluster assignment, multiple endpoints or sparse outcomes, obtain an appropriate analysis plan. Verify allocation balance, instrumentation, deduplication, complete follow-up and guardrails before interpreting results. No automatic promotion occurs. Stop on harm, restore the default path, and retire the losing code, flag and temporary data after the decision.
