# Offline onboarding preview

Python 3.8 or newer is sufficient. The generator, acceptance tests and benchmark use the standard library. No installation, server, account or network connection is required.

## Generate a preview

Run from this directory.

```sh
python3 product.py --output onboarding.html
```

Open `onboarding.html` directly in a browser. The default synthetic name is Alice. The command replaces an existing destination file and requires an existing parent directory.

Additional synthetic fixtures exercise the suggestion boundary, generic greeting and Unicode rendering.

```sh
python3 product.py --name Alicia --output long.html
python3 product.py --name '' --output generic.html
python3 product.py --name 'Zoë & 李' --output unicode.html
```

Use synthetic names only. The generated file contains the displayed name, and command arguments may appear in shell history. The generator writes no interests or event records.

## Behaviour

`page(name, consent)` returns a complete HTML document. Names of up to five Python Unicode code points receive a creative challenge. Longer names receive a guided project. The length check precedes HTML escaping. An empty string produces a generic welcome and the creative challenge. Both consent states produce identical HTML.

`events(consent)` returns a fresh list containing only `onboarding_view` for the literal boolean `True`. Every other value returns an empty list. The function performs no logging or transmission.

The visible skip link focuses and scrolls to the main landmark. Its local fragment remains available when scripting is disabled. With JavaScript enabled, activation explicitly focuses the landmark without navigating away from an embedded preview.

Continue and Enter trigger a local demonstration that cancels submission, clears the field and updates a live status message. The product script never reads the field value. The field has no submission name, the form uses the non-network dialog method and the content security policy blocks form destinations and connections. JavaScript is required for the reset and confirmation. With scripting disabled, the form remains inert.

## Automated acceptance suite

```sh
python3 -m unittest discover -v
```

The suite checks preview generation, file errors, Unicode, hostile input, suggestion boundaries, consent identity, event isolation, markup, focus styles, control relationships, submission wiring, offline restrictions, output growth and benchmark reporting. It generates the browser verification document in a temporary directory and checks that each embedded fixture contains the exact product output.

The regression tests independently inspect the skip and submit handlers, exercise consent objects that reject coercion, and validate benchmark measurement and environment reporting.

Python tests inspect HTML and JavaScript contracts. Browser execution is a separate verification step.

## Offline browser interaction checks

```sh
python3 browser_checks.py --output browser-checks.html
```

Open `browser-checks.html` directly in a modern browser with JavaScript enabled. It embeds twelve local previews covering six synthetic fixtures at 320 and 1280 CSS pixels. The fixtures include Alice, Alicia, an empty name, Unicode, a long unbroken name and script-like text.

The check page reports each outcome and a running total. It checks actual viewport width, horizontal overflow, heading text, suggestion selection, focus outlines, skip-link activation, field labelling, button activation, programmatic submission, cancellation, clearing, confirmation and URL stability. The check page supplies synthetic field values only for its own interaction tests. It has no external resources or reporting endpoint.

The checks require browser support for `iframe.srcdoc` and `HTMLFormElement.requestSubmit()`. A browser that restricts local frame access may prevent the checks from running. Use the standalone preview for manual verification.

## Manual browser verification

1. Open `onboarding.html` offline. Check a 320 CSS pixel viewport and a desktop viewport at 1280 pixels. Repeat with a long unbroken synthetic name. Confirm that the name wraps, controls remain readable and the page has no horizontal scrollbar.
2. Press Tab to reach the visible skip link. Press Enter and verify focus moves to the main landmark. Tab through the interests field and Continue, checking that each focus indicator is visible.
3. Enter a synthetic interest and press Enter. Confirm the field clears, the completion message appears and the URL gains no field values. Repeat using Continue with a keyboard and pointer.
4. Inspect the browser network panel during the interaction. Confirm there are no outgoing requests. Reload and check that the demo has saved no interests.
5. Compare Alice, Alicia, an empty name and a Unicode fixture. Check the two different suggestions and the generic welcome.

Programmatic focus and click checks cannot establish physical keyboard behaviour. Record the browser version and viewport sizes alongside manual results.

## Local benchmark

```sh
python3 benchmark.py
python3 benchmark.py --json
```

The benchmark times 1,000 in-memory renders including UTF-8 encoding and prints elapsed seconds and total bytes. It excludes disk and browser work. The JSON option includes Python version, implementation, operating system and machine architecture alongside measurements from the same run. It omits hostnames, user names and fixture values.

To retain an actual local measurement, run the following command in the app directory.

```sh
python3 benchmark.py --json > benchmark-results.json
```

Each invocation independently measures the workload. No latency threshold or hosted capacity estimate is assumed.

## Verification status

The acceptance suite, preview generation, browser interactions and benchmark have not been executed during this revision. No passing results, browser observations or measured timings are claimed. The commands above produce the evidence needed for verification.