"""Bounded process-local monitoring. Supply a tracer to enable OpenTelemetry spans."""

import json
import math
import re
import threading
import time
import uuid
from collections import Counter, deque
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass, field
from pathlib import Path

POLICY = json.loads(Path(__file__).with_name("alerts.json").read_text())
GAUGES = ("queue_depth", "gpu_utilization_pct", "db_pool_pct", "browser_lcp_ms")


@dataclass
class Request:
    id: str = field(default_factory=lambda: uuid.uuid4().hex, init=False)
    status: int = 200


def _number(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError("Expected a finite non-negative number")


class Monitor:
    def __init__(self, routes, *, log=None, tracer=None, clock=time.monotonic):
        self.routes = frozenset(routes)
        if not self.routes or not all(
            re.fullmatch(r"[a-z][a-z0-9_.]{0,62}", r) for r in self.routes
        ):
            raise ValueError("Register a fixed set of route names")
        self.log, self.tracer, self.clock = log, tracer, clock
        self._lock = threading.Lock()
        self._recent = deque(maxlen=POLICY["capacity"])
        self._totals = Counter()
        self._gauges = {}
        self._dropped_logs = 0

    @contextmanager
    def request(self, route):
        if route not in self.routes:
            raise ValueError("Unknown route")
        req = Request()
        request_id = req.id
        start = self.clock()
        ctx = (
            self.tracer.start_as_current_span(
                route, record_exception=False, set_status_on_exception=False
            )
            if self.tracer
            else nullcontext()
        )
        with ctx as span:
            try:
                yield req
                if type(req.status) is not int or not 100 <= req.status <= 599:
                    raise ValueError("Invalid status")
            except BaseException:
                req.status = 500
                raise
            finally:
                ms = round((self.clock() - start) * 1000, 3)
                self.record(route, req.status, ms)
                entry = dict(
                    ts=time.time(), request_id=request_id, route=route, status=req.status, ms=ms
                )
                if span is not None:
                    span.set_attribute("http.response.status_code", req.status)
                    entry["trace_id"] = format(span.get_span_context().trace_id, "032x")
                if self.log:
                    try:
                        self.log(json.dumps(entry, allow_nan=False))
                    except Exception:
                        # A failed log sink must not turn a committed request into a retry.
                        with self._lock:
                            self._dropped_logs += 1

    def record(self, route, status, ms):
        if route not in self.routes or type(status) is not int or not 100 <= status <= 599:
            raise ValueError("Unregistered route or status")
        _number(ms)
        with self._lock:
            self._recent.append((self.clock(), status >= 500, ms))
            self._totals[route, status // 100] += 1

    def gauge(self, name, value):
        _number(value)
        if name not in GAUGES or (name.endswith("_pct") and value > 100):
            raise ValueError("Unregistered gauge or invalid percentage")
        with self._lock:
            self._gauges[name] = (self.clock(), value)

    def snapshot(self):
        with self._lock:
            cutoff = self.clock() - POLICY["window_seconds"]
            while self._recent and self._recent[0][0] <= cutoff:
                self._recent.popleft()
            samples = list(self._recent)
            dropped = self._dropped_logs
            gauges = {k: v for k, (ts, v) in self._gauges.items() if ts > cutoff}
            totals = [
                {"route": r, "status": f"{s}xx", "count": count}
                for (r, s), count in sorted(self._totals.items())
            ]
        n = len(samples)
        ratio = sum(err for _, err, _ in samples) / n if n else None
        p95 = sorted(t for _, _, t in samples)[math.ceil(n * 0.95) - 1] if n else None
        alerts = []
        if n >= POLICY["min_requests"]:
            if ratio > POLICY["max_error_ratio"]:
                alerts.append("error_ratio")
            if p95 > POLICY["max_p95_ms"]:
                alerts.append("p95_ms")
        alerts.extend(k for k, v in gauges.items() if v > POLICY["max_" + k])
        return dict(
            dropped_logs=dropped,
            requests=n,
            error_ratio=ratio,
            p95_ms=p95,
            gauges=gauges,
            totals=totals,
            alerts=alerts,
            window_seconds=POLICY["window_seconds"],
        )

    def metrics(self):
        data = self.snapshot()
        lines = ["# TYPE sivs_requests_total counter"]
        for row in data["totals"]:
            lines.append(
                'sivs_requests_total{{route="{route}",status="{status}"}} {count}'.format(**row)
            )
        for key, v in {
            **data["gauges"],
            "p95_ms": data["p95_ms"],
            "error_ratio": data["error_ratio"],
        }.items():
            if v is not None:
                lines.append(f"sivs_{key} {v}")
        lines.append(f"sivs_dropped_logs_total {data['dropped_logs']}")
        lines.append(f"sivs_alerts {len(data['alerts'])}")
        return "\n".join(lines) + "\n"
