"""Run with a measured workload JSON file or --demo for hypothetical estimates."""

import argparse
import json
import math
from pathlib import Path

SIZES = (100, 1_000, 10_000, 100_000, 1_000_000, 10_000_000)
ASSUMPTIONS = dict(
    active_fraction=0.2,
    peak_fraction_of_active=0.05,
    actions_per_minute=6,
    requests_per_action=2,
    measured_rps_per_replica=40,
    gpu_seconds_per_request=0.03,
    target_utilisation=0.7,
    replica_hour_usd=0.05,
    gpu_hour_usd=3.5,
)


def plan(assumptions):
    if set(assumptions) != ASSUMPTIONS.keys():
        raise ValueError("Supply every field from --demo in assumptions")
    for key, value in assumptions.items():
        if type(value) not in (float, int) or not math.isfinite(value) or value < 0:
            raise ValueError(key)
    a = assumptions
    for field in ("active_fraction", "peak_fraction_of_active", "target_utilisation"):
        if not 0 < a[field] <= 1:
            raise ValueError(field)
    if a["measured_rps_per_replica"] == 0:
        raise ValueError("Benchmark per-replica throughput first")
    for users in SIZES:
        active = math.ceil(users * a["active_fraction"])
        peak = math.ceil(active * a["peak_fraction_of_active"])
        rps = peak * a["actions_per_minute"] * a["requests_per_action"] / 60
        utilisation = a["target_utilisation"]
        workers = math.ceil(rps / (a["measured_rps_per_replica"] * utilisation))
        gpu = math.ceil(rps * a["gpu_seconds_per_request"] / utilisation)
        cost = workers * a["replica_hour_usd"] + gpu * a["gpu_hour_usd"]
        yield dict(
            registered=users,
            active=active,
            peak_concurrent=peak,
            rps=round(rps, 3),
            replicas=workers,
            gpus=gpu,
            peak_compute_hour_usd=round(cost, 2),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--demo", action="store_true")
    src.add_argument("--input", type=Path)
    args = parser.parse_args()
    inputs = ASSUMPTIONS if args.demo else json.loads(args.input.read_text())
    print(
        json.dumps(
            dict(simulated=args.demo, assumptions=inputs, peak_estimates=list(plan(inputs))),
            indent=2,
        )
    )
