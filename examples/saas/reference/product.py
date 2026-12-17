"""Local, tenant-scoped ticket reporting for a trusted host."""

from html import escape

ADMIN = 'admin'
OPEN = 'open'
CLOSED = 'closed'


def example_rows():
    """Return fresh synthetic ticket dictionaries for each demonstration."""
    return [
        {'tenant': 'A', 'title': 'Restore access to the billing portal', 'status': OPEN},
        {'tenant': 'B', 'title': 'Review supplier permissions', 'status': OPEN},
        {'tenant': 'A', 'title': 'Update notification preferences', 'status': CLOSED},
        {'tenant': 'A', 'title': 'Check <export> & "download" labels', 'status': OPEN},
    ]


def _authorize(tenant, role):
    if not isinstance(tenant, str) or not tenant.strip() or role != ADMIN:
        raise PermissionError('Access denied')


def _belongs_to(tenant, row):
    return row.get('tenant') == tenant


def _text(value):
    return escape(str(value), quote=True)


_DOCUMENT = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Open tickets | Service desk</title>
<style>
* { box-sizing: border-box; }
body { margin: 0; background: #f4f6f8; color: #17283b; font: 1rem/1.55 system-ui, sans-serif; }
main { max-width: 58rem; margin: 0 auto; padding: clamp(1rem, 4vw, 3rem); }
header { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 1rem; margin-bottom: 1.5rem; }
h1 { font-size: clamp(1.65rem, 5vw, 2.25rem); line-height: 1.2; margin: 0; }
p { margin: 0; }
.brand { color: #40566d; font-weight: 600; margin-bottom: .5rem; }
.total { background: #dcefe9; color: #105341; border-radius: .5rem; padding: .6rem 1rem; font-weight: 600; }
.report { background: white; border: 1px solid #cbd5df; border-radius: .75rem; overflow: hidden; }
table { width: 100%; border-collapse: collapse; table-layout: fixed; }
caption { text-align: left; font-weight: 600; padding: 1rem; }
th, td { text-align: left; padding: .9rem 1rem; border-top: 1px solid #dce3ea; overflow-wrap: anywhere; vertical-align: top; }
th { background: #edf2f7; color: #30465e; }
th:last-child { width: 7rem; }
.status { color: #105341; font-weight: 600; }
.empty { padding: 2rem 1rem; text-align: center; color: #40566d; }
@media (max-width: 30rem) {
  th, td { padding: .75rem; }
  th:last-child { width: 5.5rem; }
}
</style>
</head>
<body>
<main>
<p class="brand">Service desk</p>
<header>
<h1>Open tickets</h1>
<p class="total">Open tickets: %s</p>
</header>
<div class="report">
<table>
<caption>Open ticket list</caption>
<thead><tr><th scope="col">Title</th><th scope="col">Status</th></tr></thead>
<tbody>
%s
</tbody>
</table>
</div>
</main>
</body>
</html>'''.replace('100%;', '100%%;')


def dashboard(tenant, role, rows):
    """Render a complete HTML document from a single pass over authorized rows."""
    _authorize(tenant, role)
    rendered = []
    for row in rows:
        if _belongs_to(tenant, row) and row.get('status') == OPEN:
            rendered.append(
                '<tr><td>{}</td><td class="status">{}</td></tr>'.format(
                    _text(row['title']), _text(row['status'])
                )
            )
    total = len(rendered)
    body = '\n'.join(rendered) if rendered else (
        '<tr><td class="empty" colspan="2">No open tickets.</td></tr>'
    )
    return _DOCUMENT % (_text(total), body)


def close(tenant, role, row):
    """Return a shallow copy after an authorized open-to-closed transition."""
    _authorize(tenant, role)
    if not _belongs_to(tenant, row):
        raise PermissionError('Access denied')
    if row.get('status') != OPEN:
        raise ValueError('Only open tickets can be closed')
    result = row.copy()
    result['status'] = CLOSED
    return result


if __name__ == '__main__':
    print(dashboard('A', ADMIN, example_rows()))
