# Interface acceptance worksheet

For each critical journey, record the persona, goal, entry point, primary action, success signal, recoverable failure and fallback. Agree on design tokens for colour, type, spacing, radius, motion and focus, then reuse semantic controls.

| State | Action to exercise | Evidence |
|---|---|---|
| Loading and empty | Throttle locally, try a new account | Stable layout, status announcement, clear first action |
| Invalid input | Submit with missing and malformed fields | Focused field, linked explanation and preserved values |
| Offline and retry | Interrupt a test request | Retry recovers without duplicating writes |
| Permission denied | Use the least privileged test role | Safe message, no sensitive content |
| Success and destructive action | Save, refresh, undo or cancel | Confirmation, persistence and recovery |

Capture desktop, tablet and narrow phone layouts plus 200% zoom. Check for horizontal scrolling, hidden controls and clipped labels. Check keyboard order, escape and focus return, accessible names, heading structure, live feedback, colour independence and reduced motion. Verify screen reader output on core paths. Include translated labels and long names when relevant. Compare screenshots against an approved baseline, review differences manually and record browser, viewport and locale. Treat untested browsers as open evidence.

## Browser evidence

For a standalone page supply app/index.html with inline assets, or app/preview.py printing one self-contained HTML document. Use `./sivs autopilot --browser` or `./sivs ux --browser`. This requires Google Chrome and Python Playwright. Set SIVS_BROWSER_PYTHON to a Python executable with Playwright installed if different from the runner. Preview generation uses the offline test workspace. Browser smoke checks use a separate Chrome profile, blocked network, 375 and 1280 pixel widths, and check for a visible heading, document overflow and initial keyboard focus when controls exist. Use only trusted local preview code. This optional smoke test cannot verify a complete journey.

Inspect reports/375.png, reports/1280.png and reports/browser.json. Evidence is cached by app source hash. Move browser.json aside to force a repeat on unchanged source. For other UIs, exercise the actual stack and store a JSON object in reports/verification.json with the exact `source` from reports/quality.json, tool, date, commands, observed results, artifact paths, limitations and a `failed` array of unresolved issues. This file is local human-supplied evidence. The reviewer receives the JSON, not the screenshot bytes. Changing it invalidates the prior review.
