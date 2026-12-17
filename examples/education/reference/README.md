# Offline lesson prototype

Turns synthetic lesson text into questions that cite their source lines, and
summarises progress. It needs Python 3 and nothing else: no packages, network
access or credentials.

**The question generator is a deterministic mock, not real AI.** It fills a fixed
template. **Use synthetic text only. Never enter actual student data.**

## Run

From this directory:

```
python3 product.py
python3 product.py --benchmark
python3 -m unittest -v
```

The demo prints cited questions, a progress summary, one deliberately invalid
input and the operational counters. It exits with code 0.

## Use from Python

```python
from product import lesson, progress

lesson('Plants need light.')
# [{'prompt': 'What does the lesson tell you here: "Plants need light." [source: line 1]',
#   'source': 'Plants need light.'}]

progress([True, False, True])
# (2, 3)
```

### lesson(text)

- Trims the whole document, then returns one question per nonempty line, in order.
- `source` is the exact line, including any whitespace inside the document.
- Cited line numbers start at 1 in the trimmed document and count blank lines.
- Raises `ValueError` for blank or non-string input.

### progress(results)

- Returns `(number_correct, number_attempted)`; an empty list gives `(0, 0)`.
- Raises `ValueError` unless given a list containing only `True` and `False`.
  `1` and `0` are rejected.

## Counters and privacy

The demo counts lessons processed, questions generated, results attempted and
validation failures. Counters have fixed names and integer values, live in memory
and disappear on exit. They never hold lesson text, answers or identifiers.
Validation messages do not repeat the rejected input.

## Performance

Both functions take time proportional to input size. `--benchmark` times 10,000
synthetic lines and results, and prints the date, Python version and platform with
the timings. To save a baseline for your machine:

```
python3 product.py --benchmark > benchmark.txt
```

No measured timings are included in this README. Local timings are a baseline only
and do not predict production load.

The test suite separately checks that 10,000 lines and 10,000 results finish within
a generous 5 seconds. That limit catches runaway cost; it is not a measured result.

## Limits and when to extend

There is no answer grading, account system, storage, web interface or multi-user
support.

| Trigger | Work needed first |
| --- | --- |
| A real model is approved | Provider interface, timeouts, retries, output validation, cost estimate |
| Progress must survive between runs | Persistent storage |
| Actual student data is proposed | Authentication, consent, retention rules, child-privacy review |
| Documents strain memory | Streaming input |
