"""Measure a repeatable local workload without recording user identifiers."""

import argparse
import json
import platform
from time import perf_counter

from product import page


NAMES = ('', 'Alice', 'Alicia', '李明', '<&>')
ROUNDS = 200


def measure():
    total_bytes = 0
    start = perf_counter()
    for _ in range(ROUNDS):
        for name in NAMES:
            total_bytes += len(page(name, False).encode('utf-8'))
    elapsed = perf_counter() - start
    return {
        'previews': ROUNDS * len(NAMES),
        'utf8_bytes': total_bytes,
        'elapsed_seconds': elapsed,
    }


def report():
    result = measure()
    result.update({
        'python_version': platform.python_version(),
        'python_implementation': platform.python_implementation(),
        'operating_system': platform.system(),
        'machine_architecture': platform.machine() or 'unknown',
        'workload': 'In-memory HTML rendering and UTF-8 encoding',
    })
    return result


def main():
    result = measure()
    print(f"{result['previews']} previews, {result['utf8_bytes']} UTF-8 bytes, {result['elapsed_seconds']:.6f} seconds")


def cli(argv=None):
    parser = argparse.ArgumentParser(description='Benchmark local onboarding generation.')
    parser.add_argument('--json', action='store_true', help='Include Python and machine details in a JSON report')
    args = parser.parse_args(argv)
    if args.json:
        print(json.dumps(report(), indent=2, sort_keys=True))
    else:
        main()


if __name__ == '__main__':
    cli()
