# Local ticket dashboard

A Python standard-library prototype for a trusted host. It generates a standalone HTML report from in-memory ticket dictionaries. No installation, network connection, account service or database is required.

## Run the example

Use Python 3.8 or later from this directory.

```sh
python3 -B product.py
```

The command prints a complete HTML document to standard output. To inspect the responsive report in a browser, save that output locally and open the resulting file.

```sh
python3 -B product.py > dashboard.html
```

The synthetic example contains two open tickets for tenant A, one closed ticket for A and one open ticket for B. The report displays the two open A tickets in their original order. Markup in a title appears as literal text. Importing `product` produces no output.

## Host integration

```python
from product import dashboard, close, example_rows

rows = example_rows()
report = dashboard('A', 'admin', rows)
rows[0] = close('A', 'admin', rows[0])
updated_report = dashboard('A', 'admin', rows)
```

Each ticket is a dictionary with `tenant`, `title` and `status` fields. Extra fields are preserved when closing. The host supplies trusted caller identity and must obtain ticket ownership from trusted records. The example does not authenticate users.

- Only the exact role `admin` and a nonblank string tenant ID are accepted. Tenant matching is case-sensitive and preserves surrounding whitespace.
- `dashboard(tenant, role, rows)` accepts an iterable, authorizes before iteration and returns escaped HTML. It includes only matching tickets with status `open`. The count and table use the same results.
- `close(tenant, role, row)` checks caller authorization and ownership before inspecting status. It returns a shallow dictionary copy with status `closed`. Nested metadata remains shared. Replace the original record in the host collection to apply the change.
- Unauthorized access raises `PermissionError`. Repeated closure and unsupported or missing statuses raise `ValueError` for an authorized owner.

The HTML is a static report with a document title, heading, caption, scoped column headers and an explicit empty state. Closing is a Python API operation. There is no browser-side mutation or persistence. Treat generated reports as tenant-specific data.

## Offline verification

Run the complete acceptance suite and collect a local timing measurement in one command.

```sh
python3 -B verify.py > verification.json
```

The runner sends individual test results to standard error and a JSON summary to standard output. It exits unsuccessfully if discovery finds no tests or the suite fails. After a successful suite it includes the measured benchmark in the JSON summary. Inspect the test counts, skipped tests, failures, errors and benchmark fields before treating the run as evidence.

To run only the acceptance tests, use standard unittest discovery.

```sh
python3 -B -m unittest discover -s . -p 'test_*.py' -v
```

The tests exercise authorization order, exact tenant isolation, filtered totals, semantic HTML, escaping, fixture independence, copy semantics, repeated closure, report refresh, single-pass iteration and command-line behavior. The report refresh test exercises the host interaction from two open tickets through zero. Additional tests validate the benchmark workload, aggregate output, timing calculations and inspection-page contents without imposing a machine-specific latency threshold.

## Browser inspection

Generate a standalone inspection page containing the populated and empty reports at 1,280 px and 375 px widths.

```sh
python3 -B verify.py --preview > inspection.html
```

Open `inspection.html` locally in a browser. Each sandboxed frame contains the actual generated report. The surrounding page allows horizontal scrolling when a frame is wider than the available screen.

At both widths, check that the heading and total are readable, both column headers remain visible, long titles wrap and the markup-bearing title appears literally. Confirm that neither the closed ticket nor tenant B's ticket appears. The populated report should show two tickets in input order. The empty report should retain the heading and table headers, show a total of zero and display `No open tickets.`

Automated tests verify frame dimensions and embedded document contents. Visual layout still requires browser inspection.

## Local performance baseline

```sh
python3 -B benchmark.py
```

The command uses 1,000 independently created synthetic tickets with 500 matching records per render. It times 100 renders with `time.perf_counter()` and prints one JSON object containing `rows`, `matching`, `renders`, `elapsed_seconds`, `mean_ms` and `generated_characters`. Fixture creation and final validation are excluded from the timed interval. The benchmark checks the displayed total against the fixture count and reports aggregate measurements without ticket titles.

For a smaller workload, call `benchmark(repetitions=10, renders=5)` from the `benchmark` module. Each repetition contributes four synthetic records. Both arguments must be positive integers.

No elapsed time has been recorded for this revision. The acceptance suite and browser inspection remain unexecuted in the implementation stage. No latency or concurrency target has been established. Local timing does not predict production capacity.

Filtering takes one pass over the input. Rendering time also depends on the amount of text escaped and emitted. Memory usage scales with matching records and generated HTML. Closing copies a dictionary in time proportional to its field count. Consider indexing and pagination if measured workloads warrant them. Durable or concurrent updates would require a separate persistence design.
