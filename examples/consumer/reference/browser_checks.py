"""Build a self-contained offline browser interaction check using synthetic fixtures."""

import argparse
from html import escape
from pathlib import Path

from product import page


FIXTURES = (
    ('Alice', False),
    ('Alicia', True),
    ('', False),
    ('Zoë & 李', True),
    ('A' * 1000, False),
    ('<script>alert(1)</script>', True),
)
WIDTHS = (320, 1280)


def browser_checks():
    frames = []
    for width in WIDTHS:
        for index, (name, consent) in enumerate(FIXTURES):
            source = escape(page(name, consent), quote=True)
            heading = escape(f'Welcome, {name}!' if name else 'Welcome!', quote=True)
            suggestion = 'creative challenge' if len(name) <= 5 else 'guided project'
            frames.append(
                f'<iframe title="Fixture {index + 1} at {width} pixels" '
                f'width="{width}" height="720" data-heading="{heading}" '
                f'data-suggestion="{suggestion}" srcdoc="{source}"></iframe>'
            )
    return '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; frame-src 'self' about:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'none'; form-action 'none'; base-uri 'none'">
<title>Offline onboarding checks</title>
<style>
* { box-sizing: border-box; }
body { margin: 1rem auto; padding: 0 1rem; max-width: 60rem; font: 1rem/1.5 system-ui, sans-serif; color: #18372e; }
h1 { font-size: 1.7rem; }
li { overflow-wrap: anywhere; margin: 0.4rem 0; }
.failed { color: #9b2015; }
.frames { overflow: auto; max-width: 100%; }
iframe { display: block; border: 0; margin-bottom: 1rem; }
</style>
</head>
<body>
<main>
<h1>Offline onboarding checks</h1>
<p id="summary" role="status">Waiting for previews to load.</p>
<ol id="results"></ol>
<p>These checks use browser focus and submission APIs. Verify physical keyboard navigation separately in the standalone preview.</p>
<div class="frames">
''' + '\n'.join(frames) + '''
</div>
</main>
<script>
function check(condition, message) {
  if (!condition) throw new Error(message);
}
function focusCheck(doc, element) {
  element.focus();
  check(doc.activeElement === element, 'Focus did not reach ' + element.tagName);
  const style = doc.defaultView.getComputedStyle(element);
  check(style.outlineStyle !== 'none' && parseFloat(style.outlineWidth) > 0,
        'Missing focus outline on ' + element.tagName);
}
async function inspect(frame) {
  const doc = frame.contentDocument;
  check(doc && doc.querySelector('main'), 'Preview did not load');
  const root = doc.documentElement;
  check(frame.contentWindow.innerWidth === Number(frame.getAttribute('width')), 'Unexpected viewport width');
  check(root.scrollWidth <= root.clientWidth, 'Horizontal overflow');
  check(doc.querySelector('h1').textContent === frame.dataset.heading, 'Incorrect welcome');
  check(doc.querySelector('section p').textContent.includes(frame.dataset.suggestion), 'Incorrect suggestion');
  check(doc.querySelectorAll('script').length === 1, 'Unexpected script markup');
  const skip = doc.querySelector('a');
  const main = doc.querySelector('main');
  const field = doc.querySelector('input');
  const button = doc.querySelector('button');
  const form = doc.querySelector('form');
  const status = doc.querySelector('[role="status"]');
  check(skip.getBoundingClientRect().height > 0, 'Skip link is not visible');
  focusCheck(doc, skip);
  skip.click();
  await new Promise(resolve => setTimeout(resolve, 50));
  check(doc.activeElement === main, 'Skip link did not focus main');
  check(field.labels.length === 1 && field.labels[0].textContent.includes('interests'), 'Missing field label');
  focusCheck(doc, field);
  focusCheck(doc, button);
  const initialURL = doc.URL;
  let cancelled = 0;
  form.addEventListener('submit', event => {
    if (event.defaultPrevented) cancelled += 1;
  });
  for (const activate of [() => button.click(), () => form.requestSubmit()]) {
    field.value = 'Synthetic drawing sample';
    status.textContent = '';
    activate();
    check(field.value === '', 'Sample was not cleared');
    check(status.textContent.includes('Demo complete'), 'Missing completion message');
    check(doc.URL === initialURL, 'Submission changed the URL');
    check(root.scrollWidth <= root.clientWidth, 'Completion message caused overflow');
  }
  check(cancelled === 2, 'Submission was not cancelled');
}
window.addEventListener('load', async () => {
  const frames = Array.from(document.querySelectorAll('iframe'));
  const summary = document.getElementById('summary');
  let passed = 0;
  for (const frame of frames) {
    const item = document.createElement('li');
    try {
      await inspect(frame);
      passed += 1;
      item.textContent = 'PASS — ' + frame.title;
    } catch (error) {
      item.className = 'failed';
      item.textContent = 'FAIL — ' + frame.title + ' — ' + error.message;
    }
    document.getElementById('results').appendChild(item);
    summary.textContent = passed + ' of ' + frames.length + ' passed. ' +
      document.querySelectorAll('#results li').length + ' checked.';
  }
  window.scrollTo(0, 0);
});
</script>
</body>
</html>
'''


def main(argv=None):
    parser = argparse.ArgumentParser(description='Write offline browser checks for onboarding.')
    parser.add_argument('--output', type=Path, default=Path('browser-checks.html'))
    args = parser.parse_args(argv)
    try:
        args.output.write_text(browser_checks(), encoding='utf-8')
    except OSError as error:
        parser.error(f'Cannot write browser checks: {error}')


if __name__ == '__main__':
    main()
