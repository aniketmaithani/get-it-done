# Local service health

Run `./sivs observe --serve` from the project root and open <http://127.0.0.1:8765/>. The synthetic fixture generates a server-error alert. Refresh after the sample window expires to see the collecting state. Run `python3 -m observability.dashboard` for an empty instance.

For real data, use the **same** objects in the app and dashboard. Run this once at startup in a development process.

```python
from threading import Thread
from analytics import Events
from observability import Monitor
from observability.dashboard import server

events = Events()
monitor = Monitor(["search", "checkout"], log=print)
dashboard = server(monitor, events, ready=lambda: True)  # replace with a bounded dependency check
Thread(target=dashboard.serve_forever, daemon=True).start()
with monitor.request("search") as req:
    # Pass req.id to your workers. Set the response code before returning.
    req.status = 200
monitor.gauge("queue_depth", 7)
# On shutdown call dashboard.shutdown(), then dashboard.server_close().
```

The loopback dashboard supports JSON at `/snapshot`, counters in [Prometheus text format](https://prometheus.io/docs/instrumenting/exposition_formats/) at `/metrics`, process liveness at `/health/live` and dependency readiness at `/health/ready`. Import only from trusted local code. The local HTTP server has no authentication. Do not expose it publicly or publish the demo as release evidence.

Use fixed operation names. The context manager logs only a generated ID, route, time, duration, status and optional trace ID. Never put URLs, request bodies, identity attributes, secrets or stack traces into those fields. The context covers the scope of the `with` block, so include response streaming if its latency matters. Catch and report operational exceptions in a sanitising error handler.

To connect [OpenTelemetry](https://opentelemetry.io/docs/languages/python/instrumentation/), install the API and SDK in the adopting app, configure its collector and pass `tracer=trace.get_tracer("service")`. Use framework instrumentation for safe trace propagation and avoid duplicate request spans. Disable body capture, restrict baggage, sample and scrub exports, and verify trace IDs across service boundaries. The bundled tests use a tracer double.

## Signals and escalation

Tune `alerts.json` against the product SLO. The monitor keeps the last 10,000 requests within five minutes per process and the latest fresh gauge value. Route and event totals reset with the process. No external notifications are sent. Wire alert delivery, deduplication and escalation to the service owner before production. Aggregate histograms centrally instead of averaging worker percentiles.

| Signal | Input | First investigation |
|---|---|---|
| Server errors | 5xx share, minimum sample count | Correlate request IDs with release time and downstream health |
| p95 latency | Elapsed milliseconds | Compare dependency spans, queue age and saturation |
| Queue depth | Worker gauge | Check oldest item, retries and stuck consumers |
| DB pool | Used capacity percentage | Inspect slow queries and pool waits |
| Browser LCP | Consented aggregate milliseconds | Check bundles, devices and image sizes |
| GPU utilisation | Worker percentage | Compare batch latency, capacity, queue pressure and hourly cost |

Keep incident evidence, owner, customer effect, mitigations and a follow-up regression. Test missing telemetry separately. An empty window cannot establish availability.
