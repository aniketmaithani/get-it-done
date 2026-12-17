# Offline AI release check

Keep the model, provider, prompt hash, schema, retrieval revision, reference-set version and evaluation timestamp with each run. Use synthetic or sanitised cases. Example reference and result files follow.

`cases.json`
```json
{"equation":{"answer":"5","sources":["lesson-2"],"allowed_tools":["calculate"]}}
```

`results.json`
```json
{"equation":{"answer":"5","sources":["lesson-2"],"tools":["calculate"],"latency_ms":390,"cost_usd":0.001}}
```

Run `python3 templates/ai_eval.py cases.json results.json --cost-limit-usd 0.05 --p95-limit-ms 800`. Supply observed tool calls from the runtime and actual provider costs. The offline checker enforces exact answers, source sets, allowed tool names, total spend and p95 latency. It never calls a provider.

For free-form content use a reviewed rubric, grounded excerpts, independent blinded evaluation and human adjudication. Source IDs alone cannot establish factual support. Include missing context, contradictory sources, unsafe tool requests, sensitive data, untrusted document instructions and provider failures. Apply authorisation and schema checks before tool execution. Separate tenant caches, bound retries, route sensitive data only to approved providers and handle unavailable models explicitly. Record feedback with consent and without full prompt content. Require a budget, owner, shutdown condition and teardown verification before provisioning GPUs.
