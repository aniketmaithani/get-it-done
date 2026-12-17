# How Sivs works

The orchestrator owns the working tree. The provider returns structured data. The test runner executes generated acceptance checks in an offline, disposable workspace. A fresh reviewer sees only the requirements, answers, contract, current application, test output, exceptions and matching external evidence.

```text
requirements → local extraction → decisions → design → implementation
                    ↑                           ↑           ↓
                 clarify                    repair ← isolated checks
                                                ↑           ↓
                                             findings ← Goldfish
                                                            ↓
                                         release report → retrospective
```

Elephant carries project state forward. Goldfish does not receive prior findings, author reasoning, workspace memory or prior chat. Both are Sivs-specific software workflows. The optional upstream [Elephant-Goldfish plugin](vendor/README.md) is a separate document-review tool.

## Control points

| Area | Implementation |
|---|---|
| Discovery | sivskit/mining.py produces bounded aggregate inventory. Human-reviewed knowledge lives in knowledge/evidence-index.json. |
| Intake | sivskit/intake.py extracts local inputs, assigns content-based IDs, detects likely conflicts and builds drafts. |
| Routing | sivskit/loop.py selects specialist checks by topic and retrieves five historical lessons by word overlap plus approved local lessons. |
| Agents | agents/roles.json defines specialist responsibilities. Run python3 agents/sync.py after edits. The project includes native agent files and the three shared skills. Specialist definitions are available to interactive sessions. The bounded CLI sends relevant checks within its turns. |
| Execution | sivskit/engines.py runs one CLI turn in a fresh working directory. sivskit/store.py validates text patches, locks each run and records snapshots. |
| Tests | sivskit/quality.py runs Python unittest with isolated imports. sivskit/browser.py optionally checks standalone pages in Chrome. |
| Learning | sivskit/memory.py proposes local improvements and records explicit promotions and rollbacks. |

## What a pass means

G0 checks intake. G1–G3 require scope, examples, architecture and tasks. G4 checks requirement-to-source and passing-test links. G5 checks execution and discovered assertion-bearing tests. G6–G9 cover security, user experience, observability and performance. G10 requires a fresh reviewer covering all IDs without findings. G11 requires a completed source revision, applicable gates and valid checks. G12 requires a matching retrospective.

Test weights are requirements 20, correctness 20, security 15, reliability 10, QA 10, UX 10, performance 5, observability 5 and maintainability 5. Only UX, performance and observability accept reasoned N/A entries. The score normalizes applicable weights. The gate also requires a README, valid mappings, no failures or skips and review of exceptions. A 100 score alone cannot unlock release.

## Trust and limits

Use a trusted checkout. A project owner can edit local reports. The checks are engineering evidence, not tamper-proof attestations. Host isolation reduces exposure when executing generated tests. It cannot guarantee containment of malicious programs or resource exhaustion. Use a disposable VM for untrusted code. Manually inspect third-party inputs and review code before launch. The provider prompt is limited to 600,000 bytes. Application snapshots are UTF-8 text and exclude generated dependency, cache and build folders. Hidden files, symlinks, binary assets and unsupported path names are outside the adapter contract. The runner updates or creates files only. Handle deletions with a reviewed diff.

Tests can miss behavior, and reviewers can be wrong. Validate actual integrations, accessibility, objectives and production controls separately. There is no infrastructure provisioning or production signoff service.
