# Get It Done (sivs)

When asked to **Build this** or start a new product, work from this root. Follow CONSTITUTION.md and OPERATING-MODEL.md. These instructions concern the product in app/. Keep maintenance of the starter separate.

1. Read the brief through `./sivs analyse`. Check requirements/README.md, inspect source material and reconcile the drafts with the user’s intent. Use only approved, sanitized inputs. Read `./sivs status` before continuing an earlier session.
2. Summarize the users, business rules, recommended architecture, trade-offs and initial acceptance cases. Ask one grouped set of consequential P0/P1 questions, giving recommended answers. Persist answers in requirements/clarifications/answers.json, preserving unrelated decisions. Reanalyse. Never silently decide a P0.
3. Follow the Elephant skill in .agents/skills/elephant/SKILL.md. Use `./sivs autopilot --engine codex` from Codex or `./sivs autopilot --engine claude` from Claude when the user wants the automated workflow. Do not invoke a runner recursively. Use interactive implementation for a large or nonstandard stack. Reuse applicable lessons and templates. Build the simplest complete flow before expanding scope.
4. Run the native product checks, then `./sivs qa`. For UI work use a real browser, exercise critical journeys and record revision-bound checks per templates/ux.md. For AI, use a fixed evaluation set. For services check observable failures, privacy and rollback. Evidence belongs in reports/. Keep app/sivs.json current.
5. Goldfish reviews from a clean context. Use `./sivs review` for a manual implementation after planning. Never approve from the implementation session. Repair specific failures and use `./sivs resume` within budget. Finish with `./sivs release-check` and report the run command, evidence, costs and residual risks. Do not imply a production launch.
6. Use specialists in agents/roles.json selectively when delegation is authorized. The orchestrator owns writes and merges. The default CLI routes expertise within bounded turns. Promote advice only with explicit human approval.

Commit coherent changes atomically when requested. Stage named files, check the staged diff, leave unrelated changes intact, use the configured author and omit co-author trailers. Do not push without permission.
