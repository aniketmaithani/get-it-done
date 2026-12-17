"""Offline acceptance checks for the generated document and public API."""

from html import escape
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from product import events, page


class Document(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.content = {}
        self.stack = []
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
        if tag not in {'meta', 'input', 'br', 'hr', 'img', 'link'}:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if self.stack and self.stack[-1] == tag:
            self.stack.pop()

    def handle_data(self, data):
        for tag in self.stack:
            self.content[tag] = self.content.get(tag, '') + data

    def all(self, tag):
        return [attrs for element, attrs in self.tags if element == tag]

    def one(self, tag):
        matches = self.all(tag)
        if len(matches) != 1:
            raise AssertionError(f'Expected one {tag}, found {len(matches)}')
        return matches[0]


class OnboardingTests(unittest.TestCase):
    def test_standalone_document(self):
        source = page('Alice', False)
        self.assertTrue(source.lower().startswith('<!doctype html>'))
        doc = Document(source)
        self.assertEqual(doc.one('html')['lang'], 'en')
        self.assertIn({'charset': 'utf-8'}, doc.all('meta'))
        self.assertTrue(doc.content['title'].strip())
        self.assertEqual(doc.content['h1'], 'Welcome, Alice!')
        self.assertEqual(source, page('Alice', False))

    def test_mobile_layout_and_focus(self):
        name = 'A' * 10000
        doc = Document(page(name, False))
        viewport = next(m['content'] for m in doc.all('meta') if m.get('name') == 'viewport')
        self.assertIn('width=device-width', viewport)
        self.assertIn('initial-scale=1', viewport)
        self.assertNotIn('user-scalable=no', viewport)
        css = doc.content['style']
        for rule in ('box-sizing: border-box', 'overflow-wrap: anywhere', 'width: 100%', 'min-width: 0', '@media (min-width:', ':focus', 'outline: 3px solid'):
            self.assertIn(rule, css)
        self.assertNotIn('overflow-x: hidden', css)
        self.assertEqual(doc.content['bdi'], name)

    def test_keyboard_navigation_and_labels(self):
        doc = Document(page('Alice', False))
        skip = doc.one('a')
        main = doc.one('main')
        self.assertEqual(skip['href'], '#' + main['id'])
        self.assertEqual(main['tabindex'], '-1')
        self.assertIn('Skip', doc.content['a'])
        self.assertNotIn('hidden', skip)
        self.assertIn('.skip { display: inline-block', doc.content['style'])
        controls = [tag for tag, attrs in doc.tags if tag in ('a', 'input', 'button')]
        self.assertEqual(controls, ['a', 'input', 'button'])
        field = doc.one('input')
        self.assertEqual(doc.one('label')['for'], field['id'])
        self.assertIn('interests', doc.content['label'].lower())
        self.assertIn(field['aria-describedby'], [p.get('id') for p in doc.all('p')])
        self.assertEqual(doc.one('button')['type'], 'submit')
        self.assertTrue(doc.content['button'].strip())
        self.assertFalse(any('disabled' in attrs for _, attrs in doc.tags))

    def test_local_submission_contract(self):
        doc = Document(page('Alicia', True))
        form = doc.one('form')
        self.assertEqual(form['method'], 'dialog')
        self.assertNotIn('action', form)
        self.assertEqual(form['autocomplete'], 'off')
        self.assertNotIn('name', doc.one('input'))
        self.assertNotIn('name', doc.one('button'))
        self.assertEqual(doc.one('input')['autocomplete'], 'off')
        script = doc.content['script']
        self.assertIn("getElementById('" + form['id'] + "')", script)
        self.assertIn("addEventListener('submit'", script)
        self.assertLess(script.index('event.preventDefault()'), script.index('form.reset()'))
        self.assertNotIn('.value', script)
        status = next(p for p in doc.all('p') if p.get('role') == 'status')
        self.assertIn("getElementById('" + status['id'] + "').textContent", script)
        self.assertEqual(status['aria-live'], 'polite')

    def test_suggestion_boundary_and_empty_name(self):
        short = Document(page('Alice', False)).content['section']
        long = Document(page('Alicia', False)).content['section']
        empty = Document(page('', True))
        self.assertIn('five-minute creative challenge', short)
        self.assertIn('guided project', long)
        self.assertNotEqual(short, long)
        self.assertEqual(empty.content['h1'], 'Welcome!')
        self.assertEqual(empty.content['section'], short)
        self.assertEqual(Document(page('A', False)).content['section'], short)

    def test_original_length_before_escaping(self):
        name = '<&>\"\''
        self.assertEqual(len(name), 5)
        short = Document(page('Alice', False)).content['section']
        self.assertEqual(Document(page(name, False)).content['section'], short)
        self.assertNotEqual(Document(page(name + 'x', False)).content['section'], short)

    def test_hostile_name_is_literal_text(self):
        name = '</bdi><script>alert(\"x\" & \'y\')</script><img src=x onerror=alert(1)>'
        source = page(name, True)
        doc = Document(source)
        baseline = Document(page('Alice', False))
        self.assertIn(escape(name, quote=True), source)
        self.assertNotIn(name, source)
        self.assertEqual(doc.content['h1'], f'Welcome, {name}!')
        self.assertEqual(doc.tags, baseline.tags)
        self.assertEqual(doc.content['script'], baseline.content['script'])
        self.assertEqual(doc.all('img'), [])

    def test_unicode_names(self):
        for name in ('Zoë', '李明', 'नमस्ते', 'ليلى', '🌱🌻🌷🌹🌼'):
            with self.subTest(name=name):
                doc = Document(page(name, False))
                self.assertEqual(doc.content['bdi'], name)
                reference = 'Alice' if len(name) <= 5 else 'Alicia'
                self.assertEqual(doc.content['section'], Document(page(reference, False)).content['section'])

    def test_consent_identity(self):
        class Pretender:
            def __bool__(self):
                raise AssertionError('Consent must not be coerced')

            def __eq__(self, other):
                raise AssertionError('Consent must not be compared by equality')

        self.assertEqual(events(True), ['onboarding_view'])
        for consent in (False, None, 0, 1, -1, 1.0, 'true', 'False', '', [], {}, (), set(), [True], {'yes': True}, object(), Pretender()):
            with self.subTest(consent=consent):
                self.assertEqual(events(consent), [])

    def test_event_isolation_and_privacy(self):
        result = events(True)
        result.append('Alice')
        self.assertEqual(events(True), ['onboarding_view'])
        self.assertEqual(events(False), [])
        for name in ('Alice', 'Alicia', 'SyntheticSample'):
            source = page(name, True)
            self.assertEqual(source, page(name, False))
            self.assertNotIn('onboarding_view', source)
            self.assertNotIn(name, Document(source).content['script'])
            self.assertNotIn(name, repr(events(True)))

    def test_offline_constraints(self):
        doc = Document(page('Alice', True))
        policy = next(m['content'] for m in doc.all('meta') if m.get('http-equiv') == 'Content-Security-Policy')
        for restriction in ("default-src 'none'", "connect-src 'none'", "form-action 'none'", "base-uri 'none'"):
            self.assertIn(restriction, policy)
        for tag, attrs in doc.tags:
            self.assertFalse({'src', 'srcset', 'action', 'formaction', 'ping'} & attrs.keys())
            if 'href' in attrs:
                self.assertTrue(attrs['href'].startswith('#'))
        self.assertNotIn('url(', doc.content['style'].lower())
        self.assertNotIn('@import', doc.content['style'].lower())
        for forbidden in ('fetch(', 'XMLHttpRequest', 'sendBeacon', 'WebSocket', 'localStorage', 'sessionStorage', 'indexedDB', 'document.cookie', 'location.', 'FormData', 'console.'):
            self.assertNotIn(forbidden, doc.content['script'])

    def test_preview_cli_utf8(self):
        script = Path(__file__).resolve().with_name('product.py')
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / 'onboarding.html'
            command = [sys.executable, str(script), '--output', 'onboarding.html']
            subprocess.run(command, cwd=directory, check=True, capture_output=True)
            self.assertEqual(target.read_text(encoding='utf-8'), page('Alice', False))
            subprocess.run(command + ['--name', 'Zoë & 李'], cwd=directory, check=True, capture_output=True)
            self.assertEqual(target.read_text(encoding='utf-8'), page('Zoë & 李', False))
            self.assertEqual(list(Path(directory).iterdir()), [target])

    def test_preview_write_error(self):
        script = Path(__file__).resolve().with_name('product.py')
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run([sys.executable, str(script), '--output', directory], cwd=directory, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Cannot write preview', result.stderr)
            self.assertNotIn('Traceback', result.stderr)

    def test_linear_output_growth(self):
        small = page('&' * 100, False)
        large = page('&' * 10000, False)
        self.assertEqual(len(large) - len(small), 9900 * len('&amp;'))
        self.assertEqual(large.count('&amp;'), 10000)


if __name__ == '__main__':
    unittest.main()
