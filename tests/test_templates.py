"""Executable contract checks for the reusable service components."""

import json
import threading
import unittest
from contextlib import nullcontext
from http.client import HTTPConnection
from types import SimpleNamespace

from analytics import Events
from experiments import arm_size, assign, evaluate
from observability import Monitor, POLICY
from observability.dashboard import sample, server


class TelemetryTests(unittest.TestCase):
    def test_strict_opt_in_and_closed_fields(self):
        events = Events()
        for absent in [None, False, 1, "yes"]:
            self.assertFalse(events.record("activated", consent=absent, channel="web"))
        for fields in ({}, {"channel": "invalid"}, {"channel": "web", "email": "hidden"}):
            with self.assertRaises(ValueError):
                events.record("activated", consent=True, **fields)
        self.assertEqual(events.snapshot(), [])
        for _ in range(2):
            events.record("activated", consent=True, channel="web")
        self.assertEqual(
            events.snapshot(), [{"event": "activated", "fields": {"channel": "web"}, "count": 2}]
        )

    def test_errors_are_observed_and_content_is_excluded(self):
        logs, attrs = [], {}
        span = SimpleNamespace(
            set_attribute=attrs.__setitem__, get_span_context=lambda: SimpleNamespace(trace_id=16)
        )

        def trace(route, **kw):
            self.assertEqual(route, "catalogue")
            self.assertFalse(kw["record_exception"] or kw["set_status_on_exception"])
            return nullcontext(span)

        app = Monitor(
            ["catalogue"], log=logs.append, tracer=SimpleNamespace(start_as_current_span=trace)
        )
        with self.assertRaisesRegex(RuntimeError, "private"):
            with app.request("catalogue") as req:
                raise RuntimeError("private")
        self.assertEqual(json.loads(logs[0])["request_id"], req.id)
        self.assertEqual(attrs["http.response.status_code"], 500)
        self.assertNotIn("private", logs[0] + app.metrics())
        with self.assertRaises(ValueError):
            app.record("catalogue?query=private", 200, 100)
        with self.assertRaises(ValueError):
            app.gauge("queue_depth", float("nan"))

    def test_log_outage_does_not_change_result(self):
        def unavailable(line):
            raise BrokenPipeError

        app = Monitor(["checkout"], log=unavailable)
        with app.request("checkout") as req:
            req.status = 201
        with self.assertRaisesRegex(RuntimeError, "original"):
            with app.request("checkout"):
                raise RuntimeError("original")
        self.assertIn("sivs_dropped_logs_total 2", app.metrics())

    def test_time_window_and_alerts(self):
        now = 100.0
        monitor = Monitor(["route"], clock=lambda: now)
        self.assertIsNone(monitor.snapshot()["error_ratio"])
        for i in range(20):
            monitor.record("route", 503 if i == 0 else 200, 1000 if i >= 18 else 80)
        monitor.gauge("db_pool_pct", 99)
        self.assertEqual(
            set(monitor.snapshot()["alerts"]), {"db_pool_pct", "error_ratio", "p95_ms"}
        )
        self.assertIn("sivs_alerts 3", monitor.metrics())
        now += POLICY["window_seconds"]
        self.assertEqual(monitor.snapshot()["requests"], 0)
        self.assertEqual(monitor.snapshot()["alerts"], [])
        self.assertIn('status="5xx"} 1', monitor.metrics())

    def test_dashboard_uses_live_counters(self):
        monitor, events = Monitor(["catalogue", "checkout"]), Events()
        sample(monitor, events)
        with server(monitor, events, port=0, demo=True, ready=lambda: False) as srv:
            thread = threading.Thread(target=srv.serve_forever, daemon=True)
            thread.start()
            try:

                def get(path, **headers):
                    conn = HTTPConnection(*srv.server_address, timeout=2)
                    try:
                        conn.request("GET", path, headers=headers)
                        r = conn.getresponse()
                        return r.status, r.read().decode()
                    finally:
                        conn.close()

                self.assertEqual(get("/health/ready")[0], 503)
                self.assertEqual(get("/health/live")[0], 200)
                self.assertEqual(get("/", Host="external.local")[0], 403)
                self.assertIn("Server errors above 2.0%", get("/")[1])
                self.assertIn("sivs_requests_total", get("/metrics")[1])
                monitor.record("checkout", 200, 25)
                self.assertEqual(json.loads(get("/snapshot")[1])["service"]["requests"], 121)
            finally:
                srv.shutdown()
                thread.join(timeout=2)


class FlagTests(unittest.TestCase):
    def test_gradual_exposure_never_reassigns(self):
        def arm(n, rollout, enabled=True, consent=True):
            return assign(
                "onboarding_v1",
                str(n),
                key=bytes(32),
                consent=consent,
                enabled=enabled,
                rollout=rollout,
            )

        self.assertIsNone(arm(1, 100, enabled=False))
        self.assertIsNone(arm(1, 100, consent=False))
        with self.assertRaises(ValueError):
            arm(1, 101)
        early = {n: arm(n, 25) for n in range(500)}
        self.assertEqual(set(early.values()), {None, "control", "treatment"})
        for n, group in early.items():
            if group:
                self.assertEqual(group, arm(n, 100))

    def test_evidence_thresholds(self):
        target = arm_size(0.1, 0.02)
        self.assertTrue(3800 < target < 3900)

        def test(a, b, safe=True):
            return evaluate(a, b, target=target, guardrail_ok=safe)["decision"]

        control = (400, 4000)
        self.assertEqual(test(control, (20, 50)), "collect")
        self.assertEqual(test(control, (2, 4000)), "review_sparse_data")
        self.assertEqual(test(control, (650, 4000), False), "hold")
        self.assertEqual(test(control, control), "hold")
        self.assertEqual(test(control, (650, 4000)), "review_uplift")
        with self.assertRaises(ValueError):
            test(control, (50, 12))


class PlanningTests(unittest.TestCase):
    def test_ai_eval_fails_closed(self):
        from templates.ai_eval import evaluate

        cases = {"t1": {"answer": "5", "sources": ["chapter2"], "allowed_tools": ["calculate"]}}
        output = dict(
            answer="5", sources=["chapter2"], tools=["calculate"], latency_ms=25, cost_usd=0.001
        )

        def passed(**kw):
            return evaluate(cases, {"t1": output | kw}, cost_limit_usd=0.01, p95_limit_ms=150)[
                "passed"
            ]

        self.assertTrue(passed())
        self.assertFalse(passed(answer="6"))
        self.assertFalse(passed(sources=[]))
        self.assertFalse(passed(tools=["export"]))
        self.assertFalse(passed(cost_usd=0.5))
        self.assertFalse(passed(latency_ms=160))
        with self.assertRaises(ValueError):
            passed(cost_usd=float("nan"))

    def test_load_projection(self):
        from templates.capacity import plan, ASSUMPTIONS

        forecasts = list(plan(ASSUMPTIONS | {"gpu_seconds_per_request": 0}))
        self.assertEqual(len(forecasts), 6)
        row = forecasts[-1]
        self.assertEqual(row["peak_concurrent"], 100000)
        self.assertEqual(row["rps"], 20000)
        self.assertEqual(row["gpus"], 0)
        self.assertEqual(row["replicas"], 715)
        with self.assertRaises(ValueError):
            list(plan(ASSUMPTIONS | {"target_utilisation": 0}))
