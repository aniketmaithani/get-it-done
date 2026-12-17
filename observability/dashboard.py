"""Loopback-only operations console. Embed server() beside a development app."""

import argparse
import json
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from string import Template

from analytics import Events
from . import Monitor, POLICY

PAGE = Template(Path(__file__).with_name("dashboard.html").read_text())


LABELS = {
    "queue_depth": "Queue depth",
    "db_pool_pct": "DB pool (%)",
    "gpu_utilization_pct": "GPU (%)",
    "browser_lcp_ms": "Browser LCP (ms)",
    "p95_ms": "p95 latency (ms)",
    "error_ratio": "Server errors",
}


def render(snapshot, events, *, demo=False):
    def table(headings, rows):
        heads = "".join(f'<th scope="col">{escape(h)}</th>' for h in headings)
        body = "".join(
            "<tr>" + "".join(f"<td>{escape(str(v))}</td>" for v in row) + "</tr>" for row in rows
        )
        if not body:
            body = f'<tr><td colspan="{len(headings)}">No samples yet</td></tr>'
        return f"<table><thead><tr>{heads}</tr></thead><tbody>{body}</tbody></table>"

    alerts = snapshot["alerts"]
    n = snapshot["requests"]
    state = (
        "Investigate"
        if alerts
        else "Collecting samples"
        if n < POLICY["min_requests"]
        else "Within thresholds"
    )
    details = ""
    for key in alerts:
        limit = POLICY["max_" + key]
        threshold = f"{limit:.1%}" if key == "error_ratio" else str(limit)
        details += f"<li>{LABELS[key]} above {threshold}</li>"
    return PAGE.substitute(
        mode="Simulated data" if demo else "Local process",
        status=state,
        attention="warn" if alerts else "",
        requests=f"{n:,}",
        window=snapshot["window_seconds"],
        errors=f"{snapshot['error_ratio']:.1%}" if n else "—",
        latency=f"{snapshot['p95_ms']:,.0f} ms" if n else "—",
        alerts=f"<ul>{details}</ul>" if details else "",
        routes=table(
            ["Route", "Status", "Requests"],
            ((r["route"], r["status"], r["count"]) for r in snapshot["totals"]),
        ),
        gauges=table(
            ["Measurement", "Latest", "Limit"],
            ((LABELS[k], v, POLICY["max_" + k]) for k, v in snapshot["gauges"].items()),
        ),
        events=table(
            ["Event", "Segment", "Count"],
            ((e["event"], ", ".join(e["fields"].values()), e["count"]) for e in events),
        ),
    )


def server(monitor, events, *, ready=lambda: True, demo=False, port=8765):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass  # Never print URLs, query strings or authorization headers.

        def do_GET(self):
            if self.headers.get("Host") not in {
                "127.0.0.1:" + str(self.server.server_port),
                "localhost:" + str(self.server.server_port),
            }:
                self.send_error(403)
                return
            status = 200
            mime = "application/json"
            if self.path == "/":
                mime = "text/html"
                body = render(monitor.snapshot(), events.snapshot(), demo=demo)
            elif self.path == "/metrics":
                mime = "text/plain; version=0.0.4"
                body = monitor.metrics()
            elif self.path == "/snapshot":
                body = json.dumps(
                    dict(service=monitor.snapshot(), events=events.snapshot(), demo=demo)
                )
            elif self.path == "/health/live":
                body = '{"live":true}'
            elif self.path == "/health/ready":
                try:
                    ok = ready() is True
                except Exception:
                    ok = False
                status = 200 if ok else 503
                body = json.dumps(dict(ready=ok))
            else:
                self.send_error(404)
                return
            encoded = body.encode()
            self.send_response(status)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'",
            )
            self.end_headers()
            self.wfile.write(encoded)

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def sample(monitor, events):
    for i in range(120):
        monitor.record(
            "catalogue" if i % 2 else "checkout", 503 if i % 30 == 0 else 200, 60 + i * 3
        )
    monitor.gauge("db_pool_pct", 42)
    monitor.gauge("queue_depth", 18)
    monitor.gauge("browser_lcp_ms", 1470)
    for event, count in (("onboarding_started", 72), ("activated", 53), ("converted", 19)):
        for _ in range(count):
            events.record(event, channel="web", consent=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    monitor, events = Monitor(["catalogue", "checkout"]), Events()
    if args.demo:
        sample(monitor, events)
    with server(monitor, events, demo=args.demo, port=args.port) as httpd:
        print(f"http://127.0.0.1:{httpd.server_port}/", flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
