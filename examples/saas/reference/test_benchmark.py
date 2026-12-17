"""Offline acceptance tests for the local performance measurement."""

import io
import json
import math
from contextlib import redirect_stdout
from pathlib import Path
import runpy
import unittest

from benchmark import benchmark
from product import dashboard, example_rows


class BenchmarkTests(unittest.TestCase):
    def test_benchmark_reports_measured_workload(self):
        result = benchmark(repetitions=3, renders=4)
        expected = dashboard('A', 'admin', example_rows() * 3)
        self.assertEqual(result['rows'], 12)
        self.assertEqual(result['matching'], 6)
        self.assertEqual(result['renders'], 4)
        self.assertEqual(result['generated_characters'], 4 * len(expected))
        self.assertTrue(math.isfinite(result['elapsed_seconds']))
        self.assertGreaterEqual(result['elapsed_seconds'], 0)
        self.assertAlmostEqual(result['mean_ms'], result['elapsed_seconds'] * 1000 / 4)

    def test_benchmark_rejects_invalid_workloads(self):
        for value in (0, -1, True, 1.5, '2', None):
            for field in ('repetitions', 'renders'):
                with self.subTest(field=field, value=value):
                    with self.assertRaises(ValueError):
                        benchmark(**{field: value})

    def test_benchmark_command_emits_aggregate_json(self):
        output = io.StringIO()
        path = Path(__file__).resolve().with_name('benchmark.py')
        with redirect_stdout(output):
            runpy.run_path(str(path), run_name='__main__')
        result = json.loads(output.getvalue())
        self.assertEqual(set(result), {'rows', 'matching', 'renders', 'elapsed_seconds',
                                       'mean_ms', 'generated_characters'})
        self.assertEqual(result['rows'], 1000)
        self.assertEqual(result['matching'], 500)
        self.assertEqual(result['renders'], 100)
        self.assertGreater(result['generated_characters'], 0)
        self.assertGreaterEqual(result['elapsed_seconds'], 0)
        self.assertTrue(math.isfinite(result['mean_ms']))
        self.assertNotIn('billing portal', output.getvalue())
        self.assertNotIn('supplier permissions', output.getvalue())


if __name__ == '__main__':
    unittest.main()
