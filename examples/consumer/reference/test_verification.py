"""Acceptance checks for offline verification and benchmark reporting."""

from contextlib import redirect_stdout
from html.parser import HTMLParser
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import benchmark
from browser_checks import FIXTURES, WIDTHS, browser_checks, main as write_checks
from product import main as write_preview, page


class CheckDocument(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.frames = []
        self.scripts = 0
        self.external = []
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == 'iframe':
            self.frames.append(attributes)
        if tag == 'script':
            self.scripts += 1
        if {'src', 'href', 'action', 'srcset'} & attributes.keys():
            self.external.append(tag)


class VerificationTests(unittest.TestCase):
    def test_browser_fixture_integrity(self):
        source = browser_checks()
        document = CheckDocument(source)
        self.assertEqual(WIDTHS, (320, 1280))
        self.assertEqual(len(document.frames), len(FIXTURES) * len(WIDTHS))
        self.assertEqual(document.scripts, 1)
        self.assertEqual(document.external, [])
        self.assertIn(('Alice', False), FIXTURES)
        self.assertIn(('Alicia', True), FIXTURES)
        self.assertTrue(any(len(name) >= 1000 for name, _ in FIXTURES))
        self.assertTrue(any('<script>' in name for name, _ in FIXTURES))
        for width in WIDTHS:
            frames = [frame for frame in document.frames if frame['width'] == str(width)]
            self.assertEqual(len(frames), len(FIXTURES))
            for frame, (name, consent) in zip(frames, FIXTURES):
                with self.subTest(width=width, name=name[:20]):
                    self.assertEqual(frame['srcdoc'], page(name, consent))
                    self.assertEqual(frame['data-heading'], f'Welcome, {name}!' if name else 'Welcome!')
                    self.assertTrue(frame['title'])
                    self.assertIn(frame['data-suggestion'], frame['srcdoc'])

    def test_browser_check_interaction_coverage(self):
        source = browser_checks()
        for operation in ('skip.click()', 'doc.activeElement === main', 'focusCheck(doc, field)',
                          'focusCheck(doc, button)', 'button.click()', 'form.requestSubmit()',
                          'event.defaultPrevented', 'doc.URL === initialURL',
                          'root.scrollWidth <= root.clientWidth', "field.value === ''",
                          'status.textContent.includes', 'cancelled === 2'):
            self.assertIn(operation, source)
        self.assertIn("connect-src 'none'", source)
        self.assertIn("form-action 'none'", source)
        self.assertNotIn('fetch(', source)
        self.assertNotIn('localStorage', source)

    def test_offline_verification_files(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory)
            preview = destination / 'onboarding.html'
            checks = destination / 'browser-checks.html'
            write_preview(['--output', str(preview)])
            write_checks(['--output', str(checks)])
            self.assertEqual(preview.read_text(encoding='utf-8'), page('Alice', False))
            self.assertEqual(checks.read_text(encoding='utf-8'), browser_checks())
            self.assertEqual(set(destination.iterdir()), {preview, checks})

    def test_benchmark_workload_and_reporting(self):
        expected_count = benchmark.ROUNDS * len(benchmark.NAMES)
        self.assertEqual(expected_count, 1000)
        expected_bytes = benchmark.ROUNDS * sum(
            len(page(name, False).encode('utf-8')) for name in benchmark.NAMES
        )
        output = StringIO()
        with patch.object(benchmark, 'page', wraps=page) as render:
            with redirect_stdout(output):
                benchmark.main()
        self.assertEqual(render.call_count, expected_count)
        self.assertTrue(all(call.args[1] is False for call in render.call_args_list))
        self.assertRegex(output.getvalue().strip(),
                         rf'^{expected_count} previews, {expected_bytes} UTF-8 bytes, [0-9]+\.[0-9]{{6}} seconds$')


if __name__ == '__main__':
    unittest.main()
