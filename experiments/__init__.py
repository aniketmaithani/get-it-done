"""Stable flag rollout and consented two-arm experiments."""

import hashlib
import hmac
import math
import re
from statistics import NormalDist


def assign(name, subject, *, key, consent=False, enabled=False, rollout=0, split=50):
    """Return None for an excluded subject. Evaluate on the server."""
    if enabled is not True or consent is not True:
        return None
    if not isinstance(key, bytes) or len(key) < 32:
        raise ValueError("Use a server-held random key of at least 32 bytes")
    if (
        not isinstance(subject, str)
        or not subject
        or not re.fullmatch(r"[a-z][a-z0-9_]{0,60}", name)
    ):
        raise ValueError("Use a versioned flag name and an opaque subject key")
    if any(type(p) is not int or not 0 <= p <= 100 for p in (rollout, split)):
        raise ValueError("Expected integer percentages")
    # Independent buckets let rollout expand without switching existing arms.
    digest = hmac.digest(key, (name + "\0" + subject).encode(), hashlib.sha256)
    if int.from_bytes(digest[:8]) * 100 >= rollout * 2**64:
        return None
    return "treatment" if int.from_bytes(digest[8:16]) * 100 < split * 2**64 else "control"


def arm_size(baseline, lift, alpha=0.05, power=0.8):
    """Approximate sample per equal arm for an absolute conversion lift."""
    if not (0 < baseline < baseline + lift < 1 and 0 < alpha < 0.5 and 0.5 < power < 1):
        raise ValueError("Specify valid conversion rates, lift, significance and power")
    q = NormalDist().inv_cdf
    p, t, avg = baseline, baseline + lift, baseline + lift / 2
    z = q(1 - alpha / 2) * math.sqrt(2 * avg * (1 - avg))
    z += q(power) * math.sqrt(p * (1 - p) + t * (1 - t))
    return math.ceil((z / lift) ** 2)


def evaluate(control, treatment, *, target, guardrail_ok, alpha=0.05):
    """Fixed horizon. Pass (unique conversions, unique exposures) for each arm."""
    if type(target) is not int or target < 1 or not 0 < alpha < 0.5:
        raise ValueError("Invalid analysis plan")
    for hits, total in (control, treatment):
        if type(hits) is not int or type(total) is not int or not 0 <= hits <= total:
            raise ValueError("Invalid counts")
    if guardrail_ok is not True:
        return {"decision": "hold"}
    if min(control[1], treatment[1]) < target:
        return {"decision": "collect"}
    if any(min(hits, total - hits) < 10 for hits, total in (control, treatment)):
        return {"decision": "review_sparse_data"}
    c, n = control
    t, m = treatment
    pooled = (c + t) / (n + m)
    delta = t / m - c / n
    z = delta / math.sqrt(pooled * (1 - pooled) * (1 / n + 1 / m))
    p = math.erfc(abs(z) / math.sqrt(2))
    return {
        "decision": "review_uplift" if delta > 0 and p < alpha else "hold",
        "absolute_lift": delta,
        "p_value": p,
    }
