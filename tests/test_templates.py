"""Executable contract checks for the reusable service components."""

import unittest

from analytics import Events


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
