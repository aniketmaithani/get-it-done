# Get It Done

`sivs` takes a folder of requirements and builds a project with Codex or Claude Code. It maps each requirement to code and tests, runs the tests in isolation, and asks a fresh reviewer to check the result. You can inspect the evidence, fix a problem, and resume from a checkpoint.

## Try it offline

Start with Python 3.11 or later and Git. The core uses the Python standard library. These steps create a separate project and analyze a sample education brief without calling an AI provider.

```sh
git clone https://github.com/aniketmaithani/get-it-done.git
cd get-it-done
./sivs init ../study-demo
cd ../study-demo
cp examples/education/brief.md requirements/incoming/
./sivs analyse
./sivs status
```

Read `specifications/OPEN-QUESTIONS.md`. Record decisions in `requirements/clarifications/answers.json` using the question IDs, then run `./sivs analyse` again. See the [input guide](requirements/README.md) for file formats and example answers.

To use the bare `sivs` command in your current shell, add the trusted starter directory to your path. For a clone at `~/get-it-done`, run `export PATH="$HOME/get-it-done:$PATH"`. Then `sivs init my-project` creates a project in a new directory. Use `./sivs` inside a project to run its own copy.

## Build and verify

Sign in to Codex CLI or Claude Code. Automatic acceptance tests require macOS with `sandbox-exec` or Linux with Bubblewrap and permitted user namespaces.

Review your inputs before building. The selected provider receives extracted requirements, decisions, selected engineering advice, application text and test evidence. Model calls can incur charges.

Open the project in Codex or Claude Code and say **Build this. Review the requirements, ask me the important questions, then build and verify it.** You can also run the workflow from the project root.

```sh
./sivs clarify
./sivs autopilot --engine codex
./sivs release-check
```

For Claude Code, use `./sivs autopilot --engine claude`. Add `--reviewer codex` to use a different provider for review. Run `./sivs costs` to inspect usage and `./sivs resume` to continue after a stop. The [operating guide](OPERATING-MODEL.md) covers provider selection, limits and recovery.

For your own project, start with a new directory and put sanitized briefs in `requirements/incoming/` in place of the sample. Each project starts with a local Git repository and no remote.

## What you get

| Need | Where to look |
|---|---|
| Requirements, business logic, assumptions and questions | specifications/ |
| Initial design, alternatives and ordered tasks | architecture/ADR-001.md and planning/design.json |
| Product, launch instructions and acceptance manifest | app/, app/README.md and app/sivs.json |
| Coverage, exceptions and signoff | reports/traceability.json, reports/quality.json and reports/RELEASE.md |
| Recovery and learning | .sivs/checkpoints/, memory/ and [operating guide](OPERATING-MODEL.md) |
| Prior engineering mistakes | [31 engineering lessons](knowledge/README.md) |
| Scaling and service signals | [Capacity](SCALE.md), [monitoring](observability/README.md), [analytics](analytics/README.md) and [experiments](experiments/README.md) |
| Product assurance | [UX](templates/ux.md), [security](templates/security.md), [AI evaluation](templates/ai.md) and [validation evidence](documentation/validation.md) |

The bounded runner is best for small text-based products with an offline Python acceptance harness. For larger systems, use the interactive workflow, native tests and product-specific release checks. Integrate the supplied monitoring and experiment components only where relevant. Nothing deploys or buys infrastructure automatically.

Run `./sivs evaluate` to exercise the starter offline. See [architecture](ARCHITECTURE.md), [operating guide](OPERATING-MODEL.md), [CLI compatibility](documentation/compatibility.md) and [project boundaries](CONSTITUTION.md).

## License

Get It Done is licensed under the [Apache License 2.0](LICENSE). The optional [Elephant-Goldfish Model](vendor/README.md) includes its [upstream license](vendor/egm/LICENSE).
