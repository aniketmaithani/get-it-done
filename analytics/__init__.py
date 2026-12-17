"""Consent-gated, aggregate-only product events with a closed schema."""

import json
from collections import Counter
from pathlib import Path
from threading import Lock

SCHEMA = json.loads(Path(__file__).with_name("catalog.json").read_text())


class Events:
    def __init__(self):
        self._counts = Counter()
        self._lock = Lock()

    def record(self, event, *, consent=False, **fields):
        """Return False without inspecting the payload if consent is absent."""
        if consent is not True:
            return False
        spec = SCHEMA["events"].get(event) if isinstance(event, str) else None
        if (
            spec is None
            or fields.keys() != spec.keys()
            or any(
                type(value) is not str or value not in spec[key] for key, value in fields.items()
            )
        ):
            raise ValueError("Unregistered event or properties")
        with self._lock:
            self._counts[event, tuple(sorted(fields.items()))] += 1
        return True

    def snapshot(self):
        with self._lock:
            return [
                dict(event=name, fields=dict(fields), count=count)
                for (name, fields), count in sorted(self._counts.items())
            ]
