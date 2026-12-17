"""Offline acceptance tests for the ticket dashboard."""

import copy
import html
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import sys
import unittest

from product import close, dashboard, example_rows


class ReportParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.attributes = []
        self.fields = {}
        self.active = None

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.attributes.append((tag, dict(attrs)))
        if tag in ('title', 'h1', 'caption', 'th', 'td', 'p'):
            self.active = tag
            self.fields.setdefault(tag, []).append('')

    def handle_data(self, data):
        if self.active:
            self.fields[self.active][-1] += data

    def handle_endtag(self, tag):
        if tag == self.active:
            self.active = None


def parse(document):
    parser = ReportParser()
    parser.feed(document)
    parser.close()
    return parser


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {'tenant': 'A', 'title': 'First request', 'status': 'open'},
            {'tenant': 'B', 'title': 'Private B request', 'status': 'open'},
            {'tenant': 'A', 'title': 'Completed request', 'status': 'closed'},
            {'tenant': 'A', 'title': 'Second request', 'status': 'open'},
        ]

    def test_tenant_filter_order_and_total(self):
        original = copy.deepcopy(self.rows)
        report = dashboard('A', 'admin', iter(self.rows))
        parsed = parse(report)
        self.assertEqual(parsed.fields['td'], ['First request', 'open', 'Second request', 'open'])
        self.assertIn('Open tickets: 2', parsed.fields['p'])
        self.assertNotIn('Private B request', report)
        self.assertNotIn('Completed request', report)
        self.assertEqual(self.rows, original)

    def test_exact_tenant_and_status_matching(self):
        rows = self.rows + [
            {'tenant': ' A ', 'title': 'Padded tenant', 'status': 'open'},
            {'tenant': 'a', 'title': 'Lowercase tenant', 'status': 'open'},
            {'tenant': 'A', 'title': 'Unexpected status', 'status': 'Open'},
        ]
        parsed = parse(dashboard(' A ', 'admin', rows))
        self.assertEqual(parsed.fields['td'], ['Padded tenant', 'open'])
        self.assertEqual(parse(dashboard('A', 'admin', rows)).fields['td'],
                         ['First request', 'open', 'Second request', 'open'])

    def test_accessible_responsive_report(self):
        report = dashboard('A', 'admin', self.rows)
        parsed = parse(report)
        self.assertEqual(parsed.fields['h1'], ['Open tickets'])
        self.assertTrue(parsed.fields['title'][0])
        self.assertEqual(parsed.fields['caption'], ['Open ticket list'])
        self.assertEqual(parsed.fields['th'], ['Title', 'Status'])
        self.assertEqual([attrs.get('scope') for tag, attrs in parsed.attributes if tag == 'th'], ['col', 'col'])
        for tag in ('main', 'table', 'thead', 'tbody'):
            self.assertEqual(parsed.tags.count(tag), 1)
        self.assertIn(('html', {'lang': 'en'}), parsed.attributes)
        self.assertTrue(any(tag == 'meta' and attrs.get('name') == 'viewport'
                            and 'width=device-width' in attrs.get('content', '')
                            for tag, attrs in parsed.attributes))
        self.assertIn('overflow-wrap: anywhere', report)
        self.assertIn('width: 100%;', report)

    def test_empty_report_is_explicit_and_private(self):
        for rows in ([], self.rows[1:3]):
            with self.subTest(rows=rows):
                report = dashboard('A', 'admin', rows)
                parsed = parse(report)
                self.assertEqual(parsed.fields['h1'], ['Open tickets'])
                self.assertIn('Open tickets: 0', parsed.fields['p'])
                self.assertEqual(parsed.fields['td'], ['No open tickets.'])
                self.assertNotIn('Private B request', report)
                self.assertNotIn('Completed request', report)

    def test_invalid_callers_denied_before_data_access(self):
        class ForbiddenRows:
            def __iter__(self):
                raise AssertionError('Rows accessed before authorization')

        class ForbiddenTicket(dict):
            def get(self, *args):
                raise AssertionError('Ticket accessed before authorization')

        callers = [('A', role) for role in ('', 'Admin', 'ADMIN', 'admin ', 'viewer', None)]
        callers.extend((tenant, 'admin') for tenant in (None, '', '   ', '\t\n', '\u2003', 0))
        for tenant, role in callers:
            with self.subTest(tenant=tenant, role=role):
                with self.assertRaises(PermissionError):
                    dashboard(tenant, role, ForbiddenRows())
                with self.assertRaises(PermissionError):
                    close(tenant, role, ForbiddenTicket())

    def test_cross_tenant_denial_precedes_status(self):
        class ForeignTicket(dict):
            def get(self, key, default=None):
                if key == 'status':
                    raise AssertionError('Foreign status inspected')
                return super().get(key, default)

        for status in ('open', 'closed', 'pending', None):
            with self.subTest(status=status):
                row = ForeignTicket(tenant='B', title='Private', status=status)
                with self.assertRaisesRegex(PermissionError, '^Access denied$'):
                    close('A', 'admin', row)
                self.assertEqual(row['status'], status)
                self.assertNotIn('Private', dashboard('A', 'admin', [row]))
        with self.assertRaises(PermissionError):
            close('A', 'admin', {'status': 'open', 'title': 'No tenant'})

    def test_close_copy_and_refresh_workflow(self):
        self.rows[0].update({'id': 37, 'metadata': {'priority': 'high'}, 'owner': None})
        original = copy.deepcopy(self.rows)
        before = dashboard('A', 'admin', self.rows)
        result = close('A', 'admin', self.rows[0])
        self.assertIsNot(result, self.rows[0])
        self.assertEqual(result, dict(original[0], status='closed'))
        self.assertEqual(self.rows, original)
        self.assertIn('Open tickets: 2', before)
        self.rows[0] = result
        after = dashboard('A', 'admin', self.rows)
        self.assertNotIn('First request', after)
        self.assertIn('Open tickets: 1', after)
        self.assertEqual(parse(after).fields['td'], ['Second request', 'open'])
        self.rows[3] = close('A', 'admin', self.rows[3])
        final = dashboard('A', 'admin', self.rows)
        self.assertIn('Open tickets: 0', final)
        self.assertIn('No open tickets.', final)

    def test_repeated_and_unsupported_transitions(self):
        closed = close('A', 'admin', self.rows[0])
        with self.assertRaises(ValueError):
            close('A', 'admin', closed)
        self.assertEqual(closed['status'], 'closed')
        for status in ('pending', 'OPEN', ' open ', '', None):
            with self.subTest(status=status):
                row = dict(self.rows[0], status=status)
                original = row.copy()
                with self.assertRaises(ValueError):
                    close('A', 'admin', row)
                self.assertEqual(row, original)
        with self.assertRaises(ValueError):
            close('A', 'admin', {'tenant': 'A', 'title': 'Missing status'})

    def test_injection_is_literal_text(self):
        payload = '<script>alert("x")</script><img src=x onerror="alert(1)"> & \'quoted\' </td><svg onload=alert(2)>'
        row = {'tenant': 'A', 'title': payload, 'status': 'open'}
        report = dashboard('A', 'admin', [row])
        parsed = parse(report)
        self.assertIn(html.escape(payload, quote=True), report)
        self.assertEqual(parsed.fields['td'], [payload, 'open'])
        self.assertFalse({'script', 'img', 'svg'}.intersection(parsed.tags))
        self.assertFalse(any(name.lower().startswith('on') for _, attrs in parsed.attributes for name in attrs))
        self.assertNotIn(payload, report)
        malicious_status = dict(row, title='Hidden ticket', status=payload)
        filtered = dashboard('A', 'admin', [malicious_status])
        self.assertNotIn('Hidden ticket', filtered)
        self.assertNotIn(payload, filtered)
        self.assertIn('Open tickets: 0', filtered)

    def test_fresh_synthetic_fixtures(self):
        first = example_rows()
        second = example_rows()
        self.assertEqual(first, second)
        self.assertIsNot(first, second)
        self.assertEqual({row['tenant'] for row in first}, {'A', 'B'})
        self.assertEqual({row['status'] for row in first}, {'open', 'closed'})
        first[0]['status'] = 'closed'
        self.assertEqual(second[0]['status'], 'open')
        self.assertIn('Open tickets: 2', dashboard('A', 'admin', second))

    def test_example_and_quiet_import(self):
        root = Path(__file__).resolve().parent
        def run(*args):
            return subprocess.run([sys.executable, '-B', '-S', *args], cwd=root,
                                  capture_output=True, text=True, check=True, timeout=10)
        imported = run('-c', 'import product')
        self.assertEqual(imported.stdout, '')
        self.assertEqual(imported.stderr, '')
        example = run('product.py')
        self.assertEqual(example.stderr, '')
        self.assertEqual(example.stdout.strip(), dashboard('A', 'admin', example_rows()))
        self.assertTrue(example.stdout.startswith('<!doctype html>'))
        self.assertTrue(example.stdout.rstrip().endswith('</html>'))
        self.assertIn('Open tickets: 2', example.stdout)
        self.assertIn('&lt;export&gt;', example.stdout)
        self.assertNotIn('Review supplier permissions', example.stdout)

    def test_single_pass_and_filtered_output_size(self):
        class Source:
            def __init__(self):
                self.passes = 0
                self.visits = 0

            def __iter__(self):
                self.passes += 1
                if self.passes > 1:
                    raise AssertionError('Unexpected second pass')
                for index in range(1000):
                    self.visits += 1
                    yield {'tenant': 'A' if index % 100 == 0 else 'B',
                           'title': 'Ticket {}'.format(index), 'status': 'open'}

        source = Source()
        report = dashboard('A', 'admin', source)
        self.assertEqual(source.passes, 1)
        self.assertEqual(source.visits, 1000)
        self.assertIn('Open tickets: 10', report)
        self.assertEqual(len(parse(report).fields['td']), 20)
        matching = [{'tenant': 'A', 'title': 'Ticket {}'.format(i), 'status': 'open'}
                    for i in range(0, 1000, 100)]
        self.assertEqual(report, dashboard('A', 'admin', matching))


if __name__ == '__main__':
    unittest.main()
