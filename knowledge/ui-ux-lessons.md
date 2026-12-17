# UI and UX lessons

See the [lesson index](evidence-index.json) for the full set of suggested checks.

## SIVS-024 · Test real viewport boundaries

**Applies to** native and embedded mobile views.

**Observation**

The mobile home screen now respects the status-bar inset.

**Why this matters**

A full-screen layout without an app bar can place controls under system chrome. Use safe areas for content and keep backgrounds full bleed where appropriate.

**Regression check**

Inspect a small device and one with a cutout in portrait and landscape. Confirm focus targets and headings remain visible.

## SIVS-025 · Wait for layout to settle

**Applies to** virtualised lists with forms.

**Observation**

The lifecycle test clears keyboard focus before locating a target in a scrolling list.

**Why this matters**

A virtualised target can be detached while the viewport changes. Wait for the keyboard transition and resolve the locator again after scrolling. Bound retries and capture failure evidence.

**Regression check**

Open the keyboard and attempt the final action repeatedly on a constrained viewport. Verify the intended control receives the tap.

## SIVS-026 · Preserve a useful error when parsing fails

**Applies to** clients behind gateways.

**Observation**

An API client test covers a non-JSON error page and checks for the HTTP status.

**Why this matters**

A proxy can return an HTML error where the application expects JSON. Check status and content type. Show a safe recovery message and correlation ID without rendering server HTML.

**Regression check**

Return an HTML failure, an empty failure and a structured response. Verify meaningful messages and sanitised diagnostics.
