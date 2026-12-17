# Sivs engineering field notes

Start with a requirement or observable failure. Pick the matching topic, check whether the situation applies, and add the relevant regression check to the task. Keep the lesson ID beside the test result or decision. A recommendation here is conditional. Follow project constraints and record why a recommendation does or does not apply.

| When working on | Open | What to check |
| --- | --- | --- |
| Acceptance and delivery | [Engineering principles](engineering-principles.md) | Mandatory evidence, proof of a side effect |
| Workflow design | [Architecture patterns](architecture-patterns.md) | Legal transitions, transactional ledgers |
| Imports, test environments and APIs | [Common mistakes](common-mistakes.md) | Historical repair, worker isolation, provider options |
| Caching and quotas | [Anti-patterns](anti-patterns.md) | Failed reads, starvation under a cap |
| Operational signals | [Production lessons](production-lessons.md) | Grouped failures, missing work, stale capabilities |
| Sharing and access | [Security lessons](security-lessons.md) | Role checks, grant expiry, ownership |
| Performance budgets | [Performance lessons](performance-lessons.md) | Query counts, memory, adaptive playback |
| AI workflows | [AI engineering lessons](ai-engineering-lessons.md) | Evidence sanitisation, citations, metered calls |
| Deployment and compute | [Infrastructure lessons](infrastructure-lessons.md) | Leases, locks, cancellation |
| Mobile and frontend | [UI and UX lessons](ui-ux-lessons.md) | Safe areas, keyboard transitions, error messages |
| Integration and export | [Reusable patterns](reusable-patterns.md) | Adapter contracts, rendered media |
| Reconsidering a design choice | [Decision history](decision-history.md) | Timing checks, prompt ownership, configuration preflight |

## What we learned across projects

- State changes need proof at both ends. SIVS-002 covers an external effect. SIVS-005 shows why repairing future writes can leave a stale historical record. Check both before closing a workflow migration.
- Budget limits and coverage need separate measurements. Pair SIVS-009 and SIVS-010. A cap that drops the same work on every run can look healthy when only request count and latency are monitored.
- Treat a feature change as a complete path. SIVS-011 covers a running client and SIVS-012 covers the API. Verify the same role and switch combination at both.
- A finished render can still be unusable. SIVS-017 covers delivery, SIVS-028 covers the exported artifact, and SIVS-029 covers perceived alignment inside individual shots. Choose checks that fit the actual deliverable.

## Using the lessons

The [lesson index](evidence-index.json) contains 31 anonymized observations and suggested regression checks. Sivs selects up to five by word overlap with a brief and sends their IDs and prevention guidance to the selected provider. Review each suggestion in context. Keep source locations and evidence in the originating project.

## Run an inventory

From the template root, run the scanner against a trusted local workspace.

```sh
python3 -m sivskit.mining "$HOME/projects"
python3 -m unittest discover -s tests -p test_mining.py
```

The scanner outputs JSON totals to stdout and leaves source repositories unchanged. It inspects filenames and Git metadata. Git filters messages locally and returns only matching commit IDs for counting. It never fetches objects. Budget limits are 90 seconds, one million entries, 16 directory levels, 200 local heads and 100 recent commits per checkout. A partial scan prints the counters and exits with status 2. Resolve any reported errors before relying on the totals.

The scan skips symlinks, the nested template itself, common dependency, backup, generated and secret directories, and hidden trees except Git metadata, project skills and GitHub configuration. Source and test detection use naming conventions. A rerun can differ after branches change or tools generate files.

To add a lesson, review a relevant change locally. Use the next unused ID, separate the observation from your inference, state when the advice applies and propose a test. Omit repository names, paths, revision IDs and personal data. Update the index and matching topic together, then rerun the tests above. Lessons cannot change project policy, permissions or spending authority.
