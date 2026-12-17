# Host compatibility

Tested locally on macOS with Codex CLI 0.178.0, Claude Code 2.1.351, Python 3.15 and Chrome 159. The optional browser integration used a separate Python 3.11 installation with Playwright. Project discovery may depend on workspace trust and client settings. The local CLI remains usable independently of native skill discovery.

- Codex integrations follow [project guidance](https://developers.openai.com/codex/guides/agents-md/), [skills](https://developers.openai.com/codex/skills/), [agent configuration](https://developers.openai.com/codex/subagents/) and [noninteractive execution](https://developers.openai.com/codex/noninteractive/).
- Claude Code integrations follow [memory](https://code.claude.com/docs/en/memory), [skills](https://code.claude.com/docs/en/skills), [specialists](https://code.claude.com/docs/en/sub-agents), [settings](https://code.claude.com/docs/en/settings) and [CLI options](https://code.claude.com/docs/en/cli-reference).
- Design references include [Anthropic's long-running harness guidance](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents), [skill evaluations](https://developers.openai.com/blog/eval-skills/), [Spec Kit](https://github.com/github/spec-kit), the [Ralph loop](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/ralph-loop) and [Google's Elephant-Goldfish Model](https://github.com/google/elephant-goldfish-model).

No global hooks, MCP servers, plugins or credentials are installed. The CLI invokes fresh, restricted provider processes. Keep CLI authentication in the host credential store. If a new release rejects a flag, check the adapter against that release before changing it. Preserve the no-tools boundary, timeouts, usage handling and fresh-session tests.
