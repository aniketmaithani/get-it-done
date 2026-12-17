"""Local, bounded discovery for the engineering knowledge base.

Only aggregate counts leave the scanner. Git filters messages locally without returning them.
"""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import time

SKIP = set(
    """
node_modules vendor target dist build coverage venv env
__pycache__ site-packages pods deriveddata artifacts generated snapshots
secrets keys credentials uploads backups logs fixtures tmp temp cache coverage-reports
envnode envpython
""".split()
)
STACKS = {
    "python": "py pyx",
    "web": "js ts tsx jsx vue svelte mjs cjs",
    "go": "go",
    "rust": "rs",
    "jvm": "java kt kts scala",
    "dart": "dart",
    "apple": "swift",
    "ruby": "rb",
    "dotnet": "cs fs",
    "php": "php",
    "native": "c cc cpp h hpp",
    "sql": "sql",
    "infra": "tf hcl",
    "shell": "sh bash zsh",
}
EXTENSIONS = {
    ext: name for name, extensions in STACKS.items() for ext in extensions.split()
}
MARKERS = set(
    """
agents.md claude.md skill.md dockerfile docker-compose.yml compose.yml package.json
pyproject.toml go.mod cargo.toml pubspec.yaml manage.py makefile requirements.txt
""".split()
)


TOPICS = {
    "correction": "fix(es|ed)?|regression|revert|hotfix",
    "quality": "tests?|qa|coverage|lint|checks?",
    "operations": "monitor|logs?|metrics?|deploy|alert|rollback|trace",
    "reliability": "retries|retry|timeouts?|duplicate|cache|lock|race",
}


def git_metadata(root, counts, topics, deadline):
    """Bound the local branch and commit counts per checkout. Never fetch."""
    env = {
        "PATH": os.defpath,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_NO_LAZY_FETCH": "1",
        "GIT_ALLOW_PROTOCOL": "",
        "GIT_OPTIONAL_LOCKS": "0",
    }

    def git(*args):
        return subprocess.check_output(
            ["git", "--no-pager", "-c", "core.fsmonitor=false", *args],
            cwd=root,
            env=env,
            timeout=min(2, max(0, deadline - time.monotonic())),
            stderr=subprocess.DEVNULL,
        ).splitlines()

    try:
        heads = git("for-each-ref", "--format=x", "--count=200", "refs/heads")
        commits = git("rev-list", "--max-count=100", "--branches")
        counts["local_branches"] += len(heads)
        counts["recent_commits"] += len(commits)
        if commits:
            for name, pattern in TOPICS.items():
                matches = git(
                    "rev-list",
                    "--no-walk=unsorted",
                    "-i",
                    "-E",
                    f"--grep=(^|[^a-z])({pattern})([^a-z]|$)",
                    *commits,
                )
                topics[name] += len(matches)
    except (OSError, subprocess.SubprocessError):
        counts["git_errors"] += 1


def inventory(root, *, max_entries=1_000_000, max_seconds=90):
    """Count top-level project families with code and nested Git checkouts separately."""
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise NotADirectoryError(root)
    deadline = time.monotonic() + max_seconds
    topics = Counter()
    counts, stacks, markers = Counter(), Counter(), Counter()
    families = set()
    own_root = Path(__file__).resolve().parents[1]
    pending = [(root, None, 0)]
    while pending:
        folder, family, depth = pending.pop()
        try:
            with os.scandir(folder) as entries:
                for item in entries:
                    counts["entries"] += 1
                    if counts["entries"] > max_entries or time.monotonic() >= deadline:
                        counts["budget_exhausted"] = 1
                        pending.clear()
                        break
                    name = item.name.lower()
                    if item.is_symlink():
                        counts["skipped_symlinks"] += 1
                        continue
                    if name == ".git" and (item.is_file() or item.is_dir()):
                        counts["git_checkouts"] += 1
                        git_metadata(folder, counts, topics, deadline)
                        continue
                    if item.is_dir(follow_symlinks=False):
                        if Path(item.path) == own_root:
                            continue
                        if name == ".claude":
                            skills = Path(item.path) / "skills"
                            if (
                                skills.is_dir()
                                and not skills.is_symlink()
                                and depth < 15
                            ):
                                pending.append((skills, family or item.name, depth + 2))
                            continue
                        if (
                            name in SKIP
                            or name.endswith(("-backups", "-backup"))
                            or (
                                name.startswith(".")
                                and name not in (".agents", ".github")
                            )
                        ):
                            continue
                        if depth == 16:
                            counts["depth_limit"] += 1
                            continue
                        home = family if depth else item.name
                        pending.append((item.path, home, depth + 1))
                    elif item.is_file(follow_symlinks=False):
                        if name in MARKERS:
                            markers[name] += 1
                        if name.endswith((".min.js", ".bundle.js", ".generated.ts")):
                            continue
                        key = (
                            EXTENSIONS.get(name.rpartition(".")[2])
                            if "." in name
                            else None
                        )
                        if key:
                            if name.startswith(("test_", "test.")) or any(
                                marker in name
                                for marker in ("_test.", ".test.", ".spec.")
                            ):
                                counts["test_files"] += 1
                            if (
                                "migrations" in Path(item.path).parts
                                and name != "__init__.py"
                            ):
                                counts["migration_files"] += 1
                            stacks[key] += 1
                            families.add(family or ".")
        except OSError:
            counts["inaccessible"] += 1
    counts["families_with_code"] = len(families)
    return {
        "counts": dict(counts),
        "source_files": dict(stacks),
        "markers": dict(markers),
        "commit_signals": dict(topics),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=Path.cwd())
    result = inventory(parser.parse_args().root)
    print(json.dumps(result, indent=2, sort_keys=True))
    if result["counts"].keys() & {
        "budget_exhausted",
        "depth_limit",
        "git_errors",
        "inaccessible",
    }:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
