"""Offline check for exact answers, required evidence and forbidden tool invocations."""

import argparse
import json
import math
from pathlib import Path


def evaluate(cases, results, *, cost_limit_usd, p95_limit_ms):
    if not cases or cases.keys() != results.keys():
        raise ValueError("Require exactly one output per reference case")

    def measure(value):
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError("Invalid measurement")
        return value

    def strings(values):
        if not isinstance(values, list) or any(type(v) is not str or not v for v in values):
            raise ValueError("Expected a list of strings")
        return set(values)

    failed, times, cost = [], [], 0.0
    for case_id, case in cases.items():
        output = results[case_id]
        times.append(measure(output["latency_ms"]))
        cost += measure(output["cost_usd"])
        if not isinstance(case["answer"], str) or not case["answer"]:
            raise ValueError("Missing reference")
        required = strings(case["sources"])
        supplied = strings(output["sources"])
        actual = strings(output["tools"])
        if (
            case["answer"] != output["answer"]
            or required != supplied
            or not actual <= strings(case["allowed_tools"])
        ):
            failed.append(case_id)
    p95 = sorted(times)[math.ceil(0.95 * len(times)) - 1]
    over_budget = cost > measure(cost_limit_usd) or p95 > measure(p95_limit_ms)
    return dict(
        passed=not failed and not over_budget,
        failures=failed,
        count=len(cases),
        cost_usd=round(cost, 8),
        latency_p95_ms=p95,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("results", type=Path)
    parser.add_argument("--cost-limit-usd", required=True, type=float)
    parser.add_argument("--p95-limit-ms", required=True, type=float)
    args = parser.parse_args()
    report = evaluate(
        json.loads(args.cases.read_text()),
        json.loads(args.results.read_text()),
        cost_limit_usd=args.cost_limit_usd,
        p95_limit_ms=args.p95_limit_ms,
    )
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["passed"] else 1)
