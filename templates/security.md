# Security review worksheet

Fill one row per data flow. Include queues, caches, scheduled tasks, file storage, support access and model providers. Record each applicable negative test with synthetic data in an isolated environment.

| Flow and data class | Principal and trust boundary | Allowed operation | Denied operation | Expiry and deletion | Owner and evidence |
|---|---|---|---|---|---|
| Example private report | Teacher to course service | Read assigned course | Read another tenant's report | Product-specific retention schedule | Attach integration test and audit event |

Before release, answer these questions with evidence.

1. Can an anonymous, disabled, revoked, lower-privilege or different-tenant account read, change or infer a protected record? Cover direct IDs, search, exports, caches, joins, jobs and object links. Assert no mutation and no private fields on denial.
2. Are sessions rotated, bounded, invalidated on sign-out and protected against unintended cross-site actions? Check request origin policy, CSRF protection for cookie sessions and secure cookie attributes.
3. Do input boundaries enforce types, sizes, ownership, rate limits, upload isolation and parameterised queries? Check duplicate submissions and retry idempotency.
4. Are credentials isolated from the repository, client bundles, errors, logs, metrics, prompts and analytics? Exercise rotation using dummy secrets and re-scan the artefacts.
5. Are backups encrypted, restore-tested and subject to retention? Confirm transport protections, provider scope, audit access, dependency scans, consent withdrawal and deletion handling.
6. Record unresolved risks, rollback owner and review date. Escalate critical findings before release.
