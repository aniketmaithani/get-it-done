"""Optional offline browser smoke check for self-contained HTML."""

import json
import os
from pathlib import Path
import sys
import tempfile


def capture(root, files, source, timeout):
    from .engines import invoke
    from .store import Stop, safe, write, now
    from .quality import run_offline

    if "preview.py" in files:
        html = run_offline(
            files,
            min(30, timeout),
            "import sys,os,runpy;sys.path.insert(0,os.getcwd());runpy.run_path('preview.py',run_name='__main__')",
        )
    elif "index.html" in files:
        html = files["index.html"]
    else:
        raise Stop(
            "Provide a standalone app/index.html or app/preview.py printing a standalone HTML page."
        )
    if len(html) > 2000000:
        raise Stop("Preview too large")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        exe = os.getenv("SIVS_BROWSER_PYTHON", sys.executable)
        data = json.loads(
            invoke(
                [exe, "-I", str(Path(__file__).resolve())], work, html, min(timeout, 60)
            )
        )
        for name in ("375.png", "1280.png"):
            safe(root / "reports").mkdir(exist_ok=True)
            safe(root / "reports" / name).write_bytes((work / name).read_bytes())
    evidence = dict(source=source, at=now(), **data)
    write(root / "reports/browser.json", evidence)
    return evidence


def smoke():
    from playwright.sync_api import sync_playwright

    html = sys.stdin.read()
    checks = []
    failed = []
    with sync_playwright() as api:
        browser = api.chromium.launch(
            channel="chrome", headless=True, chromium_sandbox=True
        )
        for width in (375, 1280):
            page = browser.new_page(
                viewport=dict(width=width, height=850),
                offline=True,
                service_workers="block",
            )
            page.set_default_timeout(4000)
            page.route("**/*", lambda route: route.abort())
            page.on("pageerror", lambda _: failed.append(f"Script error at {width}px"))
            page.set_content(html)
            if not page.get_by_role("heading").first.is_visible():
                failed.append(f"No visible heading at {width}px")
            if not page.evaluate("document.documentElement.scrollWidth<=innerWidth"):
                failed.append(f"Horizontal overflow at {width}px")
            if page.locator("button,input,select,textarea,a[href]").count():
                page.keyboard.press("Tab")
                if page.evaluate("document.activeElement===document.body"):
                    failed.append(f"No keyboard focus at {width}px")
            page.screenshot(path=f"{width}.png")
            checks.append(
                dict(
                    width=width,
                    checks=[
                        "heading",
                        "document width",
                        "first tab when controls present",
                    ],
                )
            )
            page.close()
        print(json.dumps(dict(browser=browser.version, checks=checks, failed=failed)))
        browser.close()


if __name__ == "__main__":
    smoke()
