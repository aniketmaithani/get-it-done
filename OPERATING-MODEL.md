# Operating Sivs

## Start, clarify and build

Use the project copy's `./sivs` from its root. The source checkout can also create independent copies with `./sivs init NAME`. This command copies the explicit starter manifest, initializes local Git on main and refuses an existing destination. There is no initial commit, remote or automatic push.

| Command | Effect |
|---|---|
| analyse, clarify | Local extraction, profile selection, draft PRD, questions and source matrix. Repeated analyses preserve edited Markdown. |
| plan | Ask the selected model for business rules, architecture, acceptance examples, ordered work and blockers. |
| build, autopilot, resume | Continue from the checkpoint, build, test, independently review and repair within limits. |
| status, costs | Read last checkpoint or accumulated model usage. For a current decision run release-check. |
| qa, security, ux, observe | Run the full local suite and show the evidence. The latter three also check the named dimension. These are test-backed checks, not standalone scanners. |
| observe --serve | Start a loopback dashboard with synthetic traffic. Visit http://127.0.0.1:8765 and press Ctrl-C to stop. |
| scale, scale --input workload.json | Produce simulated or supplied peak estimates. |
| review | Submit the current complete implementation to a fresh reviewer, leaving product files unchanged. Plan first. |
| release-check | Recompute the gates including current independent approval. Exit 0 for ready, 1 for failed gates, 2 for a blocked operation. |
| docs | Refresh reports/PROJECT.md using the current requirements and plan. |
| evaluate | Run the offline starter suite and regression fixtures. |
| learn, evolve | Collect proposals for verified repairs and list or manage local rules. |

The conversational path invites questions before building. The CLI writes questions to specifications/OPEN-QUESTIONS.md. It halts on P0 or model-design blockers and proceeds on advisory questions. Review P1 decisions before unattended runs. Save answers under the exact question IDs in requirements/clarifications/answers.json. Use descriptive keys for design blockers. Fix missing or unreadable files directly. One possible entry follows.

```json
{"Q-MODEL": "Use a deterministic offline provider. No student records."}
```

Re-run `./sivs analyse`. A changed input or answer resets the plan, preserves usage, and requires new review. Existing app files remain available for incremental updates. Never treat edited drafts as the authority. Move accepted requirements into the source brief.

## Control the loop

The default engine is the first installed of Codex and Claude. Sign in separately. Select one with --engine, set its model with --model and optionally choose --reviewer. A different reviewer CLI uses its default model. The same CLI still gets a fresh process per turn.

```sh
./sivs autopilot --engine codex --iterations 5 --seconds 1200 --timeout 300 --calls 12 --tokens 200000 --budget 3 --dry-run
```

These are the defaults. Remove --dry-run to execute. --verbose shows check details. Iteration and wall-clock allowances apply to one invocation. Wall time is checked before model calls and tests have their own timeout. Calls, reported tokens and reported Claude USD accumulate across resumes in the same project. Each call is counted before dispatch. The token threshold is checked between turns and one turn can exceed it. Claude receives the remaining USD allowance. Codex supplies no dollar figure. Failed or interrupted calls may omit usage. These limits do not guarantee a billing cap. Use provider-side limits too. Inspect costs before explicitly raising a ceiling.

Each repeated identical rejection stops the loop. Inspect reports/RELEASE.md, repair the actual issue or clarify the brief, then resume. Use --browser for self-contained browser checks following [the UX guide](templates/ux.md). For platform tests use a revision-bound reports/verification.json. A new report requires fresh review.

## Interactive builds

Use the project skills when the app requires native frameworks, multiple repositories, migrations, external test environments or more than 500 KB of application text. Work in small reviewed increments. Run product-native checks for each change and record the results. When the app fits the runner contract, add root app/test_*.py acceptance adapters and app/sivs.json following the examples. Use `./sivs review` then `./sivs release-check`. For code outside the snapshot limit use a separate native review and release process. Never claim Sivs verified files it could not inspect.

## Recovery and learning

State writes are atomic per file. A patch spans multiple writes. Inspect Git and .sivs/snapshots/ after interruption. Run `./sivs resume` for normal continuation. For damaged state use `./sivs restore CHECKPOINT.json` with a filename from .sivs/checkpoints/. This restores orchestration data, retains the largest recorded usage and leaves app files in place. Recover selected source files from Git or the saved snapshot after reviewing local changes.

A verified repair generates proposals in memory/improvement-proposals/. Run `./sivs learn` to refresh. Review the failed and fixed versions. Complete root_cause, prevention and regression_test in the proposal with a concise, sanitized lesson and a passing test name. Confirm the test reproduces the original failure.

- `./sivs evolve` lists candidates and active IDs.
- A human can run `./sivs evolve --approve ID` on the verified revision. Future implementation turns include the advisory text.
- `./sivs evolve --rollback ID` withdraws it. History stays in memory/rule-history.jsonl.
- `./sivs evolve --export` writes prevention text to reports/lessons.json for manual sanitization and review. No upload occurs.

Never automatically change policies, test requirements, permission settings or templates in other projects. Review a shared lesson as an ordinary versioned change.
