"""Offline AI education prototype (Python standard library only).

Questions come from an explicitly named deterministic MOCK provider. No real AI
model is called, no network is used, and only synthetic text should be supplied.
"""

import argparse
import sys
import time

SYNTHETIC_LESSON = (
    'Plants need light to grow.\n'
    'Water boils at 100 C at sea level.\n'
    '\n'
    'The Moon orbits the Earth.'
)
SYNTHETIC_RESULTS = (True, False, True)


class MockQuestionProvider:
    """Deterministic stand-in for a question generator. This is not real AI."""

    name = 'deterministic-mock'

    def generate(self, line, line_number):
        """Return a cited prompt; identical arguments give identical output."""
        return 'What does the lesson tell you here: "{}" [source: line {}]'.format(
            line.strip(), line_number
        )


def lesson(text):
    """Return one source-grounded question per nonempty line of text.

    Line numbers are 1-based positions in the trimmed document and count blank
    lines. Raises ValueError for non-string or blank input. Error messages never
    repeat the input.
    """
    if not isinstance(text, str):
        raise ValueError('lesson text must be a string')
    document = text.strip()
    if not document:
        raise ValueError('lesson text must not be blank')

    provider = MockQuestionProvider()
    questions = []
    for number, line in enumerate(document.splitlines(), start=1):
        if line.strip():
            # source is taken from the document, never from the provider.
            questions.append(
                {'prompt': provider.generate(line, number), 'source': line}
            )
    return questions


def progress(results):
    """Return (number_correct, number_attempted) for a list of strict booleans."""
    if not isinstance(results, list):
        raise ValueError('results must be a list')
    if any(type(result) is not bool for result in results):
        raise ValueError('every result must be True or False')
    return sum(results), len(results)


class Counters:
    """In-memory aggregate counts with fixed names and integer values only."""

    NAMES = (
        'lessons_processed',
        'questions_generated',
        'results_attempted',
        'validation_failures',
    )

    def __init__(self):
        self._values = {name: 0 for name in self.NAMES}

    def increment(self, name, amount=1):
        # Messages omit the rejected values so content cannot leak into logs.
        if name not in self.NAMES:
            raise ValueError('unknown counter name')
        if type(amount) is not int or amount < 0:
            raise ValueError('counter amount must be a non-negative integer')
        self._values[name] += amount

    def snapshot(self):
        """Return a copy of the current counts."""
        return dict(self._values)


def _show_lesson(text, counters, out):
    """Print questions for text; return False if the lesson was rejected."""
    try:
        questions = lesson(text)
    except ValueError as error:
        counters.increment('validation_failures')
        print('Lesson rejected: {}.'.format(error), file=out)
        return False
    counters.increment('lessons_processed')
    counters.increment('questions_generated', len(questions))
    for number, question in enumerate(questions, start=1):
        print('{}. {}'.format(number, question['prompt']), file=out)
    return True


def _show_progress(results, counters, out):
    """Print a progress summary; return False if the results were rejected."""
    try:
        correct, attempted = progress(results)
    except ValueError as error:
        counters.increment('validation_failures')
        print('Results rejected: {}.'.format(error), file=out)
        return False
    counters.increment('results_attempted', attempted)
    print('Progress: {} of {} correct'.format(correct, attempted), file=out)
    return True


def run_demo(text=SYNTHETIC_LESSON, results=None, counters=None, out=None):
    """Run the demo and return 0, or 1 if the supplied data was rejected."""
    results = list(SYNTHETIC_RESULTS) if results is None else results
    counters = Counters() if counters is None else counters
    out = sys.stdout if out is None else out

    print('Offline lesson demo', file=out)
    print(
        'NOTICE: questions come from a MOCK provider ({}), not real AI.'.format(
            MockQuestionProvider.name
        ),
        file=out,
    )
    print('NOTICE: synthetic data only. Do not enter student data.', file=out)

    print('\nQuestions', file=out)
    lesson_ok = _show_lesson(text, counters, out)

    print('\nProgress summary', file=out)
    progress_ok = _show_progress(results, counters, out)

    print('\nInvalid input example (a blank lesson, expected to fail)', file=out)
    _show_lesson('   ', counters, out)

    print('\nOperational counters (totals only)', file=out)
    for name, value in counters.snapshot().items():
        print('{}: {}'.format(name, value), file=out)
    return 0 if lesson_ok and progress_ok else 1


def run_benchmark(size=10000, out=None):
    """Time both functions on synthetic input and print a dated record."""
    out = sys.stdout if out is None else out
    text = '\n'.join('Synthetic fact {}.'.format(n) for n in range(size))
    results = [n % 2 == 0 for n in range(size)]

    started = time.perf_counter()
    lesson(text)
    lesson_seconds = time.perf_counter() - started

    started = time.perf_counter()
    progress(results)
    progress_seconds = time.perf_counter() - started

    print('Local baseline only; this does not predict production load.', file=out)
    print(
        'recorded: {}, Python {}.{}.{}, {}'.format(
            time.strftime('%Y-%m-%d'), *sys.version_info[:3], sys.platform
        ),
        file=out,
    )
    print('lesson: {} lines in {:.6f} s'.format(size, lesson_seconds), file=out)
    print('progress: {} results in {:.6f} s'.format(size, progress_seconds), file=out)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='Offline lesson demo using a mock provider and synthetic data.'
    )
    parser.add_argument(
        '--benchmark',
        action='store_true',
        help='time lesson() and progress() on synthetic input instead',
    )
    options = parser.parse_args(argv)
    return run_benchmark() if options.benchmark else run_demo()


if __name__ == '__main__':
    sys.exit(main())
