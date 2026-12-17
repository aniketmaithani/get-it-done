"""Generate a standalone onboarding preview using synthetic names."""

import argparse
from html import escape
from pathlib import Path


SHORT_NAME_LIMIT = 5
SHORT_SUGGESTION = 'Try a five-minute creative challenge.'
LONG_SUGGESTION = 'Explore a new topic with a guided project.'


def events(consent):
    """Return permitted event names without recording or transmitting them."""
    return ['onboarding_view'] if consent is True else []


def page(name, consent):
    """Render an offline document independently of telemetry consent."""
    suggestion = SHORT_SUGGESTION if len(name) <= SHORT_NAME_LIMIT else LONG_SUGGESTION
    greeting = f'Welcome, <bdi>{escape(name, quote=True)}</bdi>!' if name else 'Welcome!'
    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; form-action 'none'; base-uri 'none'; connect-src 'none'">
  <title>Welcome | First steps</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: #f2f6f1;
      color: #18372e;
      font: 1rem/1.6 system-ui, sans-serif;
      overflow-wrap: anywhere;
    }}
    .shell {{ width: 100%; max-width: 42rem; margin: 0 auto; padding: 1rem; }}
    header {{ margin-bottom: 1rem; }}
    a {{ color: #145846; text-underline-offset: 0.2em; }}
    .skip {{ display: inline-block; padding: 0.65rem 0; font-weight: 600; }}
    main {{
      background: white;
      border: 1px solid #d6e3db;
      border-radius: 1.25rem;
      padding: 1.25rem;
      min-width: 0;
      scroll-margin-top: 1rem;
    }}
    h1 {{ margin: 0 0 0.75rem; font-size: 2rem; line-height: 1.2; }}
    bdi {{ overflow-wrap: anywhere; }}
    h2 {{ margin: 0; font-size: 1.1rem; }}
    p {{ margin: 0 0 1rem; }}
    .suggestion {{ background: #e6f4ec; border-radius: 0.85rem; padding: 1rem; margin: 1.5rem 0; }}
    .suggestion p {{ margin: 0.3rem 0 0; }}
    label {{ display: block; font-weight: 700; margin-bottom: 0.4rem; }}
    input, button {{
      display: block;
      width: 100%;
      max-width: 100%;
      min-width: 0;
      min-height: 3rem;
      padding: 0.7rem 0.85rem;
      font: inherit;
      border-radius: 0.6rem;
    }}
    input {{ color: inherit; background: white; border: 1px solid #527268; }}
    button {{ background: #145846; color: white; font-weight: 700; border: 0; cursor: pointer; }}
    button:hover {{ background: #0b4032; }}
    :focus {{ outline: 3px solid #934000; outline-offset: 4px; }}
    .hint {{ margin: 0.65rem 0 1rem; color: #405c52; font-size: 0.9375rem; }}
    #status {{ margin: 1rem 0 0; font-weight: 600; }}
    #status:empty {{ margin: 0; }}
    @media (min-width: 40rem) {{
      .shell {{ padding: 2rem; }}
      main {{ padding: 2.5rem; }}
      h1 {{ font-size: 2.5rem; }}
      button {{ width: auto; padding-inline: 2rem; }}
    }}
  </style>
</head>
<body>
  <div class="shell">
    <header><a class="skip" href="#main">Skip to main content</a></header>
    <main id="main" tabindex="-1">
      <h1>{greeting}</h1>
      <p>Start with something that sparks your curiosity.</p>
      <section class="suggestion" aria-labelledby="suggestion-title">
        <h2 id="suggestion-title">A suggestion for you</h2>
        <p>{suggestion}</p>
      </section>
      <form id="preview" method="dialog" autocomplete="off">
        <label for="interests">Your interests</label>
        <input id="interests" type="text" autocomplete="off" spellcheck="false" aria-describedby="privacy">
        <p class="hint" id="privacy">Try a sample like drawing or gardening. This demo clears your entry without saving or sending it.</p>
        <button type="submit">Continue</button>
        <p id="status" role="status" aria-live="polite"></p>
      </form>
      <noscript><p>Enable JavaScript to try the local demonstration. Your entry stays on this page.</p></noscript>
    </main>
  </div>
  <script>
    const form = document.getElementById('preview');
    const main = document.getElementById('main');
    document.querySelector('.skip').addEventListener('click', function (event) {{
      event.preventDefault();
      main.focus();
      main.scrollIntoView({{block: 'start'}});
    }});
    form.addEventListener('submit', function (event) {{
      event.preventDefault();
      form.reset();
      document.getElementById('status').textContent = 'Demo complete. Your entry was cleared.';
    }});
  </script>
</body>
</html>
'''


def main(argv=None):
    parser = argparse.ArgumentParser(description='Write an offline onboarding preview.')
    parser.add_argument('--name', default='Alice', help='Synthetic display name (default: Alice)')
    parser.add_argument('--output', type=Path, default=Path('onboarding.html'), help='Destination HTML file')
    args = parser.parse_args(argv)
    try:
        args.output.write_text(page(args.name, False), encoding='utf-8')
    except OSError as error:
        parser.error(f'Cannot write preview: {error}')


if __name__ == '__main__':
    main()
