# Optional upstream plugin

[Elephant-Goldfish Model](https://github.com/google/elephant-goldfish-model/tree/c78ce56752ee0b15feacc182cb7cd92c4e58b0e8), Google LLC, Apache 2.0. The pinned subset in egm/ includes unmodified skills, personas, host manifests, references and the licence. Sivs uses its own elephant and goldfish skills for software tasks. The upstream EGM document review is available separately. This repository does not install or enable plugins globally.

To use the upstream skills in a dedicated Claude session, launch `claude --plugin-dir ./vendor/egm` then invoke `/egm:egm-review`. For Codex see [Codex integration](egm/docs/codex.md) and [host setup](egm/docs/harnesses.md). Observe the upstream approval and reviewer isolation requirements. Full EGM requires native fresh subagents. The standalone Sivs checker does not claim equivalence.
