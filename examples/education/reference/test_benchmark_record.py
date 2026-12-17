"""Acceptance test for the self-describing benchmark record."""

import os
import re
import subprocess
import sys
import unittest

import product


class BenchmarkRecordTests(unittest.TestCase):
    def test_benchmark_command_prints_complete_record(self):
        completed = subprocess.run(
            [sys.executable, os.path.abspath(product.__file__), '--benchmark'],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            timeout=30,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        version = '.'.join(str(part) for part in sys.version_info[:3])
        self.assertRegex(
            completed.stdout,
            r'recorded: \d{4}-\d{2}-\d{2}, Python '
            + re.escape('{}, {}'.format(version, sys.platform)),
        )
        self.assertRegex(completed.stdout, r'lesson: 10000 lines in \d+\.\d{6} s')
        self.assertRegex(
            completed.stdout, r'progress: 10000 results in \d+\.\d{6} s'
        )


if __name__ == '__main__':
    unittest.main()
