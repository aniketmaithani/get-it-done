# AI engineering lessons

See the [lesson index](evidence-index.json) for the full set of suggested checks.

## SIVS-018 · Minimise evidence before inference

**Applies to** retrieval, evaluation and report generation.

**Observation**

The summary path sanitises user-entered evidence and labels it as untrusted input.

**Why this matters**

Free text can carry personal data or instructions unrelated to the task. Allowlist required fields, redact sensitive content, delimit evidence and enforce tool permissions outside the model.

**Regression check**

Use synthetic contact details and conflicting instructions. Inspect the outbound payload and assert that no external action occurs.

## SIVS-019 · Validate citations against the supplied pages

**Applies to** document assistants.

**Observation**

The test exercises a chapter-wide explanation and rejects a citation outside its supplied source pages.

**Why this matters**

Different page numbering schemes can generate plausible but unverifiable citations. Bind each response to a document version and an explicit page set. Validate citations and surface uncertainty when unsupported.

**Regression check**

Provide mismatched printed and indexed pages. Require rejection or bounded repair of out-of-set references.

## SIVS-020 · Track the cost of each generation

**Applies to** metered model calls.

**Observation**

Generation records capture provider input, output and total token usage.

**Why this matters**

A total provider bill alone cannot identify a costly workflow or failed retry. Record request outcome, duration, usage and model version per attempt without retaining the prompt. Treat missing usage as unknown.

**Regression check**

Exercise success, timeout, fallback and missing accounting. Reconcile the request budget against all attempts.
