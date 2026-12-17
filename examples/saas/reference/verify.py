"""Run offline acceptance tests and measure the local dashboard workload."""

import argparse
from html import escape
import json
from pathlib import Path
import sys
import unittest

from benchmark import benchmark
from product import ADMIN, dashboard, example_rows


def inspection_page():
    """Build a self-contained browser preview at two explicit viewport widths."""
    rows = example_rows()
    reports = (
        ('Populated', dashboard('A', ADMIN, rows)),
        ('Empty', dashboard('A', ADMIN, rows[1:3])),
    )
    panels = []
    for width, device in ((1280, 'Desktop'), (375, 'Mobile')):
        for state, report in reports:
            label = '{} · {} · {} px'.format(device, state, width)
            panels.append(
                '<section><h2>{}</h2><div class="viewport">'
                '<iframe sandbox title="{}" width="{}" height="520" '
                'srcdoc="{}"></iframe></div></section>'.format(
                    escape(label, quote=True), escape(label, quote=True),
                    width, escape(report, quote=True)
                )
            )
    return '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ticket dashboard inspection</title>
<style>
body { margin: 0; padding: 1rem; font: 1rem/1.5 system-ui, sans-serif; color: #17283b; }
main { max-width: 82rem; margin: auto; }
section { margin-block: 2rem; }
h2 { font-size: 1.15rem; }
.viewport { overflow-x: auto; border: 1px solid #cbd5df; }
iframe { display: block; border: 0; }
</style>
</head>
<body>
<main>
<h1>Ticket dashboard inspection</h1>
<p>Check both report states at each width. Each frame uses the actual dashboard HTML.</p>
<p>Confirm that the populated report shows two tickets, the markup appears literally, and the empty report shows zero tickets. Check wrapping and table readability.</p>
''' + '\n'.join(panels) + '''
</main>
</body>
</html>'''


def verify():
    """Discover the complete suite and benchmark only after successful tests."""
    root = Path(__file__).resolve().parent
    suite = unittest.defaultTestLoader.discover(str(root), pattern='test_*.py')
    result = unittest.TextTestRunner(stream=sys.stderr, verbosity=2).run(suite)
    summary = {
        'tests_run': result.testsRun,
        'failures': len(result.failures),
        'errors': len(result.errors),
        'skipped': len(result.skipped),
        'unexpected_successes': len(result.unexpectedSuccesses),
        'expected_failures': len(result.expectedFailures),
        'successful': result.testsRun > 0 and result.wasSuccessful(),
    }
    if summary['successful']:
        summary['benchmark'] = benchmark(repetitions=250, renders=100)
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preview', action='store_true',
                        help='Print the standalone browser inspection page instead of running tests')
    args = parser.parse_args(argv)
    if args.preview:
        print(inspection_page())
        return 0
    summary = verify()
    print(json.dumps(summary, sort_keys=True, allow_nan=False))
    return 0 if summary['successful'] else 1


if __name__ == '__main__':
    sys.exit(main())
