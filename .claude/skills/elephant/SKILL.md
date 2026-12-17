---
name: elephant
description: Carry decisions, requirements, failures and remaining work across Sivs sessions. Use for planning, resuming, repairing or handing off a build.
---

# Elephant

Work from the Sivs root. Read CONSTITUTION.md and run `./sivs status`. Reconcile the checkpoint with `./sivs analyse`, the actual diff, the incoming briefs and recorded answers. The brief takes precedence over stale memory.

1. Identify the next uncovered requirement. Check planning/design.json, reports/traceability.json and memory/project-context.md when present. Select applicable knowledge IDs. Keep a list of assumptions, change boundaries and open issues.
2. Ask the smallest set of consequential questions with suggested answers and trade-offs. Record decisions in requirements/clarifications/answers.json. Never fabricate an answer for a blocker.
3. Use `./sivs resume` for the bounded runner. For interactive work, own one end-to-end change, including negative tests, operating signals and user-facing states. Preserve unrelated work and accepted regression tests.
4. Check the new behavior. On failure, record the symptom, root cause and smallest regression. On interruption leave a reproducible next step. Reuse only validated rules.
5. Give Goldfish the requirement IDs, decisions, current artifact, tests and externally observed results. Exclude author reasoning, previous reviews and proposed conclusions. Use `./sivs review` for a clean independent turn after interactive implementation.

Return scope, evidence, unresolved risks and next action. Never promote your own changes or bypass review.
