"""Measure local dashboard rendering using synthetic, in-memory records."""

import json
from time import perf_counter

from product import ADMIN, OPEN, dashboard, example_rows


def benchmark(repetitions=250, renders=100):
    """Measure repeated rendering, excluding fixture creation and validation."""
    for value in (repetitions, renders):
        if type(value) is not int or value < 1:
            raise ValueError('Workload sizes must be positive integers')

    rows = [row for _ in range(repetitions) for row in example_rows()]
    matching = sum(row['tenant'] == 'A' and row['status'] == OPEN for row in rows)
    generated_characters = 0
    start = perf_counter()
    for _ in range(renders):
        report = dashboard('A', ADMIN, rows)
        generated_characters += len(report)
    elapsed = perf_counter() - start

    if '<p class="total">Open tickets: {}</p>'.format(matching) not in report:
        raise RuntimeError('Rendered total differs from the fixture count')
    if generated_characters != len(report) * renders:
        raise RuntimeError('Report length changed across identical workloads')

    return {
        'rows': len(rows),
        'matching': matching,
        'renders': renders,
        'elapsed_seconds': elapsed,
        'mean_ms': elapsed * 1000 / renders,
        'generated_characters': generated_characters,
    }


if __name__ == '__main__':
    print(json.dumps(benchmark(), sort_keys=True, allow_nan=False))
