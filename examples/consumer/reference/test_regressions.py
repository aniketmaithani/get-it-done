"""Regression checks for local navigation, privacy and benchmark evidence."""

from contextlib import redirect_stdout
from html.parser import HTMLParser
from io import StringIO
import json
import platform
import unittest
from unittest.mock import patch

import benchmark
from product import events, page


class PreviewParser(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.elements = []
        self.in_script = False
        self.script = ''
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))
        if tag == 'script':
            self.in_script = True

    def handle_endtag(self, tag):
        if tag == 'script':
            self.in_script = False

    def handle_data(self, data):
        if self.in_script:
            self.script += data


class RegressionTests(unittest.TestCase):
    def test_skip_focus_without_frame_navigation(self):
        doc = PreviewParser(page('Alice', False))
        links = [attrs for tag, attrs in doc.elements if tag == 'a']
        targets = [attrs for tag, attrs in doc.elements if tag == 'main']
        self.assertEqual(len(links), 1)
        self.assertEqual(len(targets), 1)
        self.assertEqual(links[0]['href'], '#' + targets[0]['id'])
        self.assertEqual(targets[0]['tabindex'], '-1')
        self.assertIn("document.querySelector('.skip').addEventListener('click'", doc.script)
        handler = doc.script.split("addEventListener('click'", 1)[1].split('});', 1)[0]
        self.assertLess(handler.index('event.preventDefault()'), handler.index('main.focus()'))
        self.assertIn('main.scrollIntoView(', handler)
        self.assertNotIn('location', doc.script)

    def test_submit_handler_independently_cancels_navigation(self):
        doc = PreviewParser(page('Alicia', True))
        handler = doc.script.split("addEventListener('submit'", 1)[1].split('});', 1)[0]
        self.assertLess(handler.index('event.preventDefault()'), handler.index('form.reset()'))
        self.assertIn('Demo complete', handler)
        for forbidden in ('.value', 'FormData', 'fetch(', 'sendBeacon', '.submit(', 'innerHTML'):
            self.assertNotIn(forbidden, handler)
        for tag, attrs in doc.elements:
            if tag in ('input', 'button'):
                self.assertNotIn('name', attrs)
                self.assertNotIn('formaction', attrs)

    def test_consent_cannot_influence_rendering(self):
        class Uncoercible:
            def __bool__(self):
                raise AssertionError('Rendering must not evaluate consent')

            def __eq__(self, other):
                raise AssertionError('Rendering must not compare consent')

        consent = Uncoercible()
        for name in ('', 'Alice', 'Alicia', '李&<', 'A' * 4096):
            with self.subTest(length=len(name)):
                self.assertEqual(page(name, consent), page(name, True))
                self.assertEqual(page(name, consent), page(name, False))
        self.assertEqual(events(consent), [])

    def test_benchmark_json_environment_and_measurements(self):
        output = StringIO()
        with redirect_stdout(output):
            benchmark.cli(['--json'])
        result = json.loads(output.getvalue())
        self.assertEqual(result['previews'], 1000)
        self.assertEqual(result['python_version'], platform.python_version())
        self.assertEqual(result['python_implementation'], platform.python_implementation())
        self.assertEqual(result['machine_architecture'], platform.machine() or 'unknown')
        self.assertEqual(result['operating_system'], platform.system())
        self.assertGreaterEqual(result['elapsed_seconds'], 0)
        self.assertEqual(result['utf8_bytes'], benchmark.ROUNDS * sum(
            len(page(name, False).encode('utf-8')) for name in benchmark.NAMES
        ))
        self.assertEqual(set(result), {
            'previews', 'utf8_bytes', 'elapsed_seconds', 'python_version',
            'python_implementation', 'operating_system', 'machine_architecture', 'workload',
        })
        self.assertNotIn('Alice', output.getvalue())
        self.assertNotIn('Alicia', output.getvalue())

    def test_benchmark_elapsed_time_uses_measured_interval(self):
        with patch.object(benchmark, 'perf_counter', side_effect=[100.0, 100.125]):
            result = benchmark.measure()
        self.assertEqual(result['elapsed_seconds'], 0.125)
        self.assertEqual(result['previews'], benchmark.ROUNDS * len(benchmark.NAMES))
        self.assertGreater(result['utf8_bytes'], 0)


if __name__ == '__main__':
    unittest.main()
