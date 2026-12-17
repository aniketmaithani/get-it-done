"""Get It Done with sivs. Run from a project root or use sivs init to create one."""

import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
from . import loop, memory
from .store import Stop, digest, load, lock, read, safe, save, snapshot, write

ROOT = loop.ROOT
BUILD = ("plan", "build", "resume", "autopilot", "review")
CHECK = ("qa", "security", "ux", "observe", "release-check")
LOCAL = (
    "init",
    "analyse",
    "clarify",
    "status",
    "restore",
    "costs",
    "learn",
    "evolve",
    "scale",
    "docs",
    "evaluate",
)


def parse(argv):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=LOCAL + BUILD + CHECK)
    p.add_argument(
        "target",
        nargs="?",
        help="New directory for init or checkpoint filename for restore",
    )
    for flag in ("engine", "reviewer"):
        p.add_argument(
            "--" + flag,
            choices=("auto", "codex", "claude"),
            default="auto" if flag == "engine" else None,
        )
    p.add_argument("--model")
    for name, n in dict(
        iterations=5, calls=12, seconds=1200, timeout=300, tokens=200000, budget=3.0
    ).items():
        p.add_argument("--" + name, type=type(n), default=n, help=f"default {n}")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--approve", metavar="PROPOSAL")
    g.add_argument("--rollback", metavar="RULE")
    g.add_argument("--export", action="store_true")
    p.add_argument("--input", type=Path, help="Workload assumptions JSON for scale")
    for name in ("serve", "dry-run", "verbose", "browser"):
        p.add_argument("--" + name, action="store_true")
    opt = p.parse_args(argv)
    if bool(opt.target) != (opt.command in ("init", "restore")):
        p.error("Only init and restore require a target")
    if (opt.approve or opt.rollback or opt.export) and opt.command != "evolve":
        p.error("Use evolve to change local advice")
    if opt.input and opt.command != "scale" or opt.serve and opt.command != "observe":
        p.error("Use scale --input or observe --serve")
    for k, v in vars(opt).items():
        if type(v) in (int, float) and (not math.isfinite(v) or v <= 0):
            p.error(k + " must be positive")
    return opt


def init(target):
    dest = Path(target).expanduser().absolute()
    if dest.exists() or dest.is_symlink():
        raise Stop("Choose a new directory. Nothing was overwritten.")
    manifest = ROOT / "sivskit/files.txt"
    paths = manifest.read_text().splitlines()
    for name in paths:
        if (
            not name
            or Path(name).is_absolute()
            or ".." in Path(name).parts
            or not safe(ROOT / name).is_file()
        ):
            raise Stop("Invalid starter manifest entry " + name)
    dest.mkdir(parents=True)
    for name in paths:
        (dest / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, dest / name)
    subprocess.run(["git", "init", "-q", "-b", "main", str(dest)], check=True)
    print(
        f"Created {dest}. Drop sanitized briefs into requirements/incoming/ and run ./sivs analyse there."
    )


def show(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))


def execute(root, opt):
    c = opt.command
    if opt.dry_run:
        show(
            dict(
                options=vars(opt) | {"input": str(opt.input or "")},
                root=str(root),
                uses_provider=c in BUILD,
            )
        )
        return 0
    if c == "init":
        init(opt.target)
        return 0
    if c == "evaluate":
        return subprocess.call(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
            cwd=ROOT,
        )
    if not all(
        (root / f).is_file()
        for f in ("sivs", "sivskit/cli.py", "requirements/README.md")
    ):
        raise Stop("Run from your project root or use ./sivs init NAME.")
    if c == "observe" and opt.serve:
        return subprocess.call(
            [sys.executable, "-m", "observability.dashboard", "--demo"], cwd=ROOT
        )
    if c in ("status", "costs"):
        s = load(root)
        if c == "costs":
            show(
                dict(
                    usage=s.get("usage", {}),
                    note="USD reported by Claude. Unpriced calls have unknown cost. Interrupted calls may omit usage.",
                )
            )
        else:
            fields = (
                "phase",
                "attempts",
                "last_checkpoint",
                "next_action",
                "pending_tasks",
                "blocked_tasks",
                "usage",
                "quality_gates",
            )
            info = {k: s[k] for k in fields if k in s}
            if s.get("finished_source") and s["finished_source"] != digest(
                snapshot(root)
            ):
                info.update(
                    phase="source changed",
                    quality_gates={},
                    next_action="Run ./sivs qa.",
                )
            show(dict(last_checkpoint_state=info, live_check="./sivs release-check"))
        return 0
    with lock(root):
        if c == "restore":
            print(memory.restore(root, opt.target)["next_action"])
            return 0
        if c == "scale":
            from templates.capacity import ASSUMPTIONS, plan

            assumptions = read(opt.input.resolve()) if opt.input else ASSUMPTIONS
            report = dict(
                simulated=not opt.input,
                assumptions=assumptions,
                peak_estimates=list(plan(assumptions)),
            )
            write(root / "reports/capacity.json", report)
            show(report)
            return 0
        if c == "evolve" and not opt.approve:
            show(memory.evolve(root, opt))
            return 0
        if c in BUILD:
            state = loop.build(root, opt)
            print(state["phase"], state["next_action"])
            if opt.verbose:
                show(state["quality_gates"])
            return 0
        brief, s = loop.analyse(root)
        if c in ("analyse", "clarify"):
            print(
                len(brief["requirements"]),
                "requirements.",
                brief["profile"],
                "profile.",
            )
            for q in brief["questions"]:
                print(q["priority"], q["id"], q["question"], q["recommendation"])
            print("See specifications/OPEN-QUESTIONS.md and requirements/README.md.")
            return 2 if s["blocked_tasks"] else 0
        if c == "docs":
            doc = [
                "# " + root.name,
                "",
                "## Scope",
                *(f"- {r['id']} · {r['text']}" for r in brief["requirements"]),
                "",
                "## Plan",
                json.dumps(s.get("design", {}), indent=2, ensure_ascii=False),
                "",
                "## Validation",
                "Run ./sivs release-check for current evidence. See reports/traceability.json and app/README.md.",
            ]
            write(root / "reports/PROJECT.md", "\n".join(doc) + "\n")
            print("Updated reports/PROJECT.md")
            return 0
        result = loop.inspect_app(root, brief, s, opt)
        save(
            root,
            s,
            "verified"
            if result["releasable"]
            else "blocked"
            if s["blocked_tasks"]
            else "checked",
            "Read reports/RELEASE.md.",
        )
        if c == "learn":
            show(memory.learn(root, result))
        elif c == "evolve":
            show(memory.evolve(root, opt, result))
        else:
            print((root / "reports/RELEASE.md").read_text())
            if opt.verbose:
                show(result)
            if c == "release-check":
                return 0 if result["releasable"] else 1
            if c != "qa":
                return (
                    0 if result["dimensions"][c] is not False and result["valid"] else 1
                )
            return 0 if result["valid"] else 1
    return 0


def main(argv=None):
    try:
        return execute(Path.cwd().resolve(), parse(argv))
    except (Stop, ValueError, KeyError, OSError, subprocess.SubprocessError) as e:
        print("Stopped.", e, file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("Interrupted. See ./sivs status before resuming.", file=sys.stderr)
        return 130
