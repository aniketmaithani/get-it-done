# Validation record

These historical results predate the rename to `sivs`. Local runs on 17 December 2026 used synthetic briefs. The three example folders preserve generated application text and tests. They contain no live accounts or provider transcripts.

| Brief | Live build and review | Final acceptance tests | Offline regression injected |
|---|---|---:|---|
| Enterprise SaaS | Codex | 18 | Bypass admin authorization |
| Education | Claude Code | 30 | Count all attempts as correct |
| Consumer onboarding | Codex | 23 | Accept truthy consent instead of a strict boolean |

All three revisions passed their independent reviews after iteration. The first harness runs exposed repeated requests to run tests and missing browser evidence. The initial runs omitted historical advice to isolate synthetic inputs. Education resumed after the loop handoff was fixed. The UI runs required separate browser evidence and a fresh review. An attempted SaaS browser test inside the offline unit sandbox failed. The earlier application snapshot was restored and checked outside that sandbox in a separate offline browser profile.

Chrome 159 with Playwright ran at widths 375 and 1280. The dashboard showed populated and empty tables without clipped cells or page overflow. The onboarding flow had a keyboard-reachable skip link, labelled input, submission, clearing and a status announcement. The reusable smoke checker was also exercised separately on both pages. Other browsers and assistive technology were not tested.

A fourth project started with a fresh checkout, two shopping-cart discount requirements and no prior state. Claude Code implemented it and Codex identified invalid-input cases. Claude repaired them and Codex accepted the revised product. The command-line release check passed with 17 application tests after six model turns. This live run used the regular lesson selection. No deployment was performed.

Run `./sivs evaluate` to replay local checks. Framework tests use controlled model responses for interruption, budget, rejection, stale evidence, recovery, promotion and rollback. The example test runs the actual application suites twice each, once with an intentional fault and once with the original source restored in memory. It does not call providers or repeat interactive browser checks. Live model outputs vary.

Linux isolation, native discovery in every editor, non-Python product builds, cloud releases, production scale and billing controls were outside this validation.
