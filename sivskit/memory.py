"""Local proposals and explicit, reversible promotion of advisory rules."""

import json
import re
from pathlib import Path
from .store import Stop, digest, event, read, safe, save, write
from .intake import SECRET


def learn(root, result):
    ledger = safe(root / "memory/failures.jsonl")
    if not result["releasable"] or not ledger.exists():
        return []
    proposals = []
    for line in ledger.read_text().splitlines():
        row = json.loads(line)
        if (
            row["fingerprint"] != result["fingerprint"]
            or row["source"] == result["source"]
        ):
            continue
        key = digest([row["source"], row["findings"]])[:12]
        path = root / "memory/improvement-proposals" / (key + ".json")
        if not safe(path).exists():
            write(
                path,
                dict(
                    id=key,
                    problem=row["findings"],
                    failed=row["source"],
                    fixed=result["source"],
                    tests=result["run"]["passed"],
                    root_cause="",
                    prevention="",
                    regression_test="",
                ),
            )
        proposals.append(key)
    return sorted(set(proposals))


def evolve(root, opt, result=None):
    path = root / "memory/active.json"
    active = read(path, {})
    key = opt.approve or opt.rollback
    if not key:
        if opt.export:
            write(
                root / "reports/lessons.json",
                {k: v["prevention"] for k, v in active.items()},
            )
        return dict(
            active=list(active),
            proposed=[
                f.stem for f in (root / "memory/improvement-proposals").glob("*.json")
            ],
        )
    if not re.fullmatch("[a-f0-9]{12}", key):
        raise Stop("Invalid proposal ID")
    if opt.rollback:
        if key not in active:
            raise Stop("Inactive rule")
        event(root, "rule-history", action="rollback", rule=active.pop(key))
    else:
        proposal = read(root / "memory/improvement-proposals" / (key + ".json"))
        if (
            not proposal
            or not result["releasable"]
            or proposal["fixed"] != result["source"]
        ):
            raise Stop("A verified fix is required for this revision.")
        if key in active:
            raise Stop("Already active")
        for field in ("prevention", "root_cause", "regression_test"):
            value = proposal[field]
            if (
                not isinstance(value, str)
                or not value.strip()
                or SECRET.search(value)
                or len(value) > 600
            ):
                raise Stop("Complete and sanitize " + field + " in the proposal.")
        if proposal["regression_test"] not in result["run"]["passed"]:
            raise Stop("Select a passing regression test")
        active[key] = {
            k: proposal[k]
            for k in ("prevention", "root_cause", "regression_test", "fixed")
        }
        event(root, "rule-history", action="approve", id=key, rule=active[key])
    write(path, active)
    return dict(active=list(active))


def restore(root, key):
    if not key or Path(key).name != key or not key.endswith(".json"):
        raise Stop("Use a checkpoint filename under .sivs/checkpoints")
    folder = root / ".sivs/checkpoints"
    state = read(folder / key)
    if not state or state.get("schema") != 1:
        raise Stop("Unknown checkpoint")
    for path in safe(folder).glob("*.json"):
        item = read(path)
        for k, v in item["usage"].items():
            state["usage"][k] = max(state["usage"].get(k, 0), v)
    state.update(
        quality_gates={},
        finished_source=None,
        completed_tasks=[],
        requirements_coverage={},
    )
    save(
        root,
        state,
        "restored",
        "Check the working tree and resume. App files were left in place.",
    )
    return state
