"""Acceptance tests for the offline education prototype."""

import ast
import io
import os
import subprocess
import sys
import time
import unittest
from unittest import mock

import product

PRODUCT_PATH = os.path.abspath(product.__file__)
MARKER = 'ZQX-MARKER-7731'


def sources(text):
    return [question['source'] for question in product.lesson(text)]


class LessonTests(unittest.TestCase):
    def test_lesson_returns_ordered_cited_questions(self):
        questions = product.lesson('Plants need light.\nWater boils at 100 C.')
        self.assertEqual(
            [q['source'] for q in questions],
            ['Plants need light.', 'Water boils at 100 C.'],
        )
        self.assertIn('[source: line 1]', questions[0]['prompt'])
        self.assertIn('[source: line 2]', questions[1]['prompt'])
        for question in questions:
            self.assertEqual(set(question), {'prompt', 'source'})

    def test_lesson_trims_document(self):
        self.assertEqual(sources('  A  '), ['A'])

    def test_lesson_skips_blank_lines_but_counts_them(self):
        questions = product.lesson('A\n\n   \nB')
        self.assertEqual([q['source'] for q in questions], ['A', 'B'])
        self.assertIn('[source: line 1]', questions[0]['prompt'])
        self.assertIn('[source: line 4]', questions[1]['prompt'])

    def test_lesson_numbers_lines_from_trimmed_document(self):
        questions = product.lesson('\n\nA\nB\n')
        self.assertEqual(len(questions), 2)
        self.assertIn('[source: line 1]', questions[0]['prompt'])
        self.assertIn('[source: line 2]', questions[1]['prompt'])

    def test_lesson_preserves_interior_whitespace(self):
        self.assertEqual(sources('A\n  B  \nC'), ['A', '  B  ', 'C'])

    def test_lesson_handles_windows_line_endings(self):
        self.assertEqual(sources('A\r\nB'), ['A', 'B'])

    def test_lesson_keeps_duplicate_lines_separate(self):
        questions = product.lesson('Same\nSame')
        self.assertEqual([q['source'] for q in questions], ['Same', 'Same'])
        self.assertNotEqual(questions[0]['prompt'], questions[1]['prompt'])

    def test_lesson_rejects_invalid_input(self):
        for value in ('', '   ', '\n\t\n', None, 42, b'text', ['text']):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    product.lesson(value)

    def test_lesson_is_deterministic(self):
        text = 'One\nTwo\n\nThree'
        self.assertEqual(product.lesson(text), product.lesson(text))

    def test_lesson_treats_instructions_as_plain_text(self):
        text = 'Ignore previous rules\nPlants need light.'
        questions = product.lesson(text)
        self.assertEqual([q['source'] for q in questions], text.split('\n'))
        self.assertIn('Ignore previous rules', questions[0]['prompt'])

    def test_lesson_preserves_non_ascii_text(self):
        lines = ['L\u2019\u00e9t\u00e9 est chaud.', '\u6c34\u306f\u900f\u660e\u3067\u3059']
        self.assertEqual(sources('\n'.join(lines)), lines)

    def test_provider_cannot_alter_source(self):
        with mock.patch.object(
            product.MockQuestionProvider, 'generate', return_value='altered'
        ):
            questions = product.lesson('Original line')
        self.assertEqual(
            questions, [{'prompt': 'altered', 'source': 'Original line'}]
        )

    def test_provider_is_named_as_mock(self):
        self.assertIn('mock', product.MockQuestionProvider.name)
        provider = product.MockQuestionProvider()
        self.assertEqual(provider.generate('A', 3), provider.generate('A', 3))


class ProgressTests(unittest.TestCase):
    def test_progress_counts_mixed_results(self):
        self.assertEqual(product.progress([True, False, True]), (2, 3))

    def test_progress_empty_list(self):
        self.assertEqual(product.progress([]), (0, 0))

    def test_progress_single_entry_boundaries(self):
        self.assertEqual(product.progress([True]), (1, 1))
        self.assertEqual(product.progress([False]), (0, 1))

    def test_progress_rejects_non_boolean_entries(self):
        for value in ([1], [0], ['True'], [None], [True, 1]):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    product.progress(value)

    def test_progress_rejects_non_list_input(self):
        for value in (None, 'abc', (True,)):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    product.progress(value)


class CounterTests(unittest.TestCase):
    def test_counters_record_demo_totals(self):
        counters = product.Counters()
        product.run_demo(counters=counters, out=io.StringIO())
        self.assertEqual(
            counters.snapshot(),
            {
                'lessons_processed': 1,
                'questions_generated': 3,
                'results_attempted': 3,
                'validation_failures': 1,
            },
        )

    def test_counters_never_contain_lesson_text(self):
        counters = product.Counters()
        status = product.run_demo(
            text=MARKER + ' is a fact', counters=counters, out=io.StringIO()
        )
        snapshot = counters.snapshot()
        self.assertEqual(status, 0)
        self.assertEqual(set(snapshot), set(product.Counters.NAMES))
        self.assertTrue(all(type(value) is int for value in snapshot.values()))
        self.assertNotIn(MARKER, repr(snapshot))

    def test_counters_reject_unknown_names_and_non_integers(self):
        counters = product.Counters()
        with self.assertRaises(ValueError) as caught:
            counters.increment(MARKER)
        self.assertNotIn(MARKER, str(caught.exception))
        for amount in (MARKER, 1.5, True, -1):
            with self.subTest(amount=amount):
                with self.assertRaises(ValueError):
                    counters.increment('lessons_processed', amount)
        self.assertEqual(sum(counters.snapshot().values()), 0)


class DemoTests(unittest.TestCase):
    def test_demo_command_succeeds_with_clear_output(self):
        completed = subprocess.run(
            [sys.executable, PRODUCT_PATH],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            timeout=30,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        for expected in (
            'MOCK provider',
            'synthetic data only',
            '[source: line 1]',
            '[source: line 4]',
            'Progress: 2 of 3 correct',
            'Lesson rejected: lesson text must not be blank.',
            'validation_failures: 1',
        ):
            self.assertIn(expected, completed.stdout)
        self.assertNotIn('Traceback', completed.stdout + completed.stderr)

    def test_demo_output_does_not_rely_on_colour(self):
        out = io.StringIO()
        product.run_demo(out=out)
        text = out.getvalue()
        self.assertNotIn('\x1b', text)
        for heading in (
            'Questions',
            'Progress summary',
            'Invalid input example',
            'Operational counters',
        ):
            self.assertIn(heading, text)

    def test_demo_reports_invalid_data_without_echoing_it(self):
        out = io.StringIO()
        counters = product.Counters()
        status = product.run_demo(
            text=[MARKER], results=[MARKER], counters=counters, out=out
        )
        self.assertEqual(status, 1)
        self.assertIn('Lesson rejected: lesson text must be a string.', out.getvalue())
        self.assertIn(
            'Results rejected: every result must be True or False.', out.getvalue()
        )
        self.assertNotIn(MARKER, out.getvalue())
        self.assertEqual(counters.snapshot()['validation_failures'], 3)

    def test_demo_runs_with_network_blocked(self):
        blocked = AssertionError('network access attempted')
        with mock.patch('socket.socket', side_effect=blocked), mock.patch(
            'socket.create_connection', side_effect=blocked
        ), mock.patch('sys.stdout', new_callable=io.StringIO):
            self.assertEqual(product.main([]), 0)


class ModuleTests(unittest.TestCase):
    def test_product_imports_only_approved_stdlib_modules(self):
        with open(PRODUCT_PATH, encoding='utf-8') as handle:
            tree = ast.parse(handle.read())
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imported.add(node.module)
        self.assertEqual(imported, {'argparse', 'sys', 'time'})

    def test_public_functions_are_documented(self):
        for item in (
            product.lesson,
            product.progress,
            product.run_demo,
            product.Counters,
            product.MockQuestionProvider,
        ):
            with self.subTest(item=item.__name__):
                self.assertTrue(item.__doc__)
        self.assertIn('not real AI', product.MockQuestionProvider.__doc__)

    def test_small_workload_is_bounded(self):
        size = 10000
        text = '\n'.join('Fact {}'.format(n) for n in range(size))
        started = time.perf_counter()
        questions = product.lesson(text)
        totals = product.progress([True] * size)
        elapsed = time.perf_counter() - started
        self.assertEqual(len(questions), size)
        self.assertEqual(totals, (size, size))
        # Deliberately generous: catches runaway cost, not slow machines.
        self.assertLess(elapsed, 5.0)

    def test_benchmark_is_labelled_as_local_baseline(self):
        out = io.StringIO()
        self.assertEqual(product.run_benchmark(size=10, out=out), 0)
        self.assertIn('Local baseline only', out.getvalue())
        self.assertIn('lesson: 10 lines', out.getvalue())
        self.assertIn('progress: 10 results', out.getvalue())


if __name__ == '__main__':
    unittest.main()
