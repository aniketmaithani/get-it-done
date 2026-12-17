"""Offline checks for the browser inspection document and verification CLI."""

from contextlib import redirect_stdout
from html.parser import HTMLParser
import io
import unittest

from product import dashboard, example_rows
from verify import inspection_page, main


class FrameParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.frames = []
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        if tag == 'iframe':
            self.frames.append(dict(attrs))


class InspectionTests(unittest.TestCase):
    def test_preview_contains_both_states_at_both_widths(self):
        document = inspection_page()
        parser = FrameParser()
        parser.feed(document)
        parser.close()
        self.assertEqual(len(parser.frames), 4)
        self.assertEqual(len({frame['title'] for frame in parser.frames}), 4)
        rows = example_rows()
        expected = {
            'Populated': dashboard('A', 'admin', rows),
            'Empty': dashboard('A', 'admin', rows[1:3]),
        }
        observed = set()
        for frame in parser.frames:
            state = 'Populated' if 'Populated' in frame['title'] else 'Empty'
            self.assertIn(state, frame['title'])
            self.assertIn(frame['width'], ('375', '1280'))
            self.assertEqual(frame['srcdoc'], expected[state])
            self.assertIn('sandbox', frame)
            self.assertFalse(frame['sandbox'])
            self.assertNotIn('src', frame)
            observed.add((frame['width'], state))
        self.assertEqual(observed, {(width, state) for width in ('375', '1280')
                                    for state in expected})
        self.assertNotIn('script', parser.tags)
        self.assertNotIn('Review supplier permissions', document)
        self.assertNotIn('Update notification preferences', document)

    def test_preview_command_emits_only_standalone_html(self):
        output = io.StringIO()
        with redirect_stdout(output):
            exit_code = main(['--preview'])
        self.assertEqual(exit_code, 0)
        self.assertEqual(output.getvalue().strip(), inspection_page())
        self.assertTrue(output.getvalue().startswith('<!doctype html>'))
        self.assertTrue(output.getvalue().rstrip().endswith('</html>'))

    def test_preview_preserves_escaped_ticket_text(self):
        parser = FrameParser()
        parser.feed(inspection_page())
        parser.close()
        for frame in parser.frames:
            report = frame['srcdoc']
            if 'Populated' in frame['title']:
                self.assertIn('Open tickets: 2', report)
                self.assertIn('Check &lt;export&gt; &amp; &quot;download&quot; labels', report)
                self.assertNotIn('<export>', report)
            else:
                self.assertIn('Open tickets: 0', report)
                self.assertIn('No open tickets.', report)
                self.assertNotIn('billing portal', report)


if __name__ == '__main__':
    unittest.main()
