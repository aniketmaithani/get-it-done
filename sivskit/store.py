"""Local state, single writer, atomic files, bounded snapshots."""

from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile


class Stop(Exception):
    """Actionable stop, never a successful build."""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def safe(path):
    if any(p.is_symlink() for p in [path, *path.parents]):
        raise Stop(f"Refusing symlink: {path}")
    return path


def write(path, content):
    safe(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(
        "w", dir=path.parent, delete=False, encoding="utf-8"
    ) as f:
        try:
            f.write(
                content
                if isinstance(content, str)
                else json.dumps(content, indent=2, ensure_ascii=False) + "\n"
            )
            f.flush()
            os.fsync(f.fileno())
            os.replace(f.name, path)
        finally:
            Path(f.name).unlink(missing_ok=True)


def read(path, default=None):
    return json.loads(path.read_text()) if safe(path).exists() else default


@contextmanager
def lock(root):
    folder = safe(root / ".sivs")
    folder.mkdir(mode=0o700, exist_ok=True)
    with safe(folder / "lock").open("a") as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Stop(
                "Another Sivs run owns this project. Use status before retrying."
            )
        yield


def load(root):
    state = read(root / ".sivs/state.json", {})
    if not isinstance(state, dict) or (
        state
        and (
            state.get("schema") != 1
            or not isinstance(state.get("attempts"), int)
            or not isinstance(state.get("usage"), dict)
        )
    ):
        raise Stop("Invalid state. Recover with ./sivs restore CHECKPOINT.")
    return state


def save(root, state, phase, action):
    state.update(phase=phase, status=phase, next_action=action, last_checkpoint=now())
    write(
        root
        / ".sivs/checkpoints"
        / (state["last_checkpoint"].replace(":", "-") + ".json"),
        state,
    )
    write(root / ".sivs/state.json", state)
    write(
        root / "memory/project-context.md",
        f"# {root.name}\n\nPhase {phase}. {action}\n\n"
        f"Attempt {state['attempts']}. See .sivs/state.json and reports/ for evidence.\n",
    )


def event(root, ledger, **record):
    file = safe(root / "memory" / (ledger + ".jsonl"))
    file.parent.mkdir(exist_ok=True)
    with file.open("a") as stream:
        stream.write(json.dumps(dict(record, at=now())) + "\n")


IGNORED = {"__pycache__", "node_modules", ".venv", ".git", "dist", "build"}


def app_path(root, name):
    if (
        not isinstance(name, str)
        or len(name) > 200
        or not re.fullmatch(r"[a-zA-Z0-9_@.+/-]+", name)
        or any(
            p.startswith((".", "-")) or p == "" or p in IGNORED for p in name.split("/")
        )
    ):
        raise Stop(f"Invalid app path {name!r}")
    return safe(root / "app" / name)


def snapshot(root):
    base = safe(root / "app")
    files = {}
    size = 0
    for path in sorted(base.rglob("*")):
        if any(p in IGNORED for p in path.relative_to(base).parts):
            continue
        safe(path)
        if path.is_dir():
            continue
        name = path.relative_to(base).as_posix()
        app_path(root, name)
        size += path.stat().st_size
        if not path.is_file() or size > 500_000:
            raise Stop(
                "App source exceeds the text snapshot limit. Split the project into smaller modules."
            )
        files[name] = path.read_text()
    return files


def apply(root, files, expected):
    if (
        not isinstance(files, dict)
        or not files
        or not all(isinstance(v, str) for v in files.values())
    ):
        raise Stop("Expected a nonempty file map.")
    if len(files) > 150 or len(json.dumps(files)) > 500000:
        raise Stop("Patch too large. Split the implementation.")
    paths = {k: app_path(root, k) for k in files}
    if len({k.casefold() for k in paths}) != len(paths):
        raise Stop("Conflicting app paths")
    for name, path in paths.items():
        if path.is_dir() or any(
            p.is_file() or p in paths.values() for p in path.parents
        ):
            raise Stop(f"Path conflict: {name}")
    before = snapshot(root)
    if digest(before) != expected:
        raise Stop("App changed during generation. Retry from the new source.")
    combined = before | files
    if (
        len({k.casefold() for k in combined}) != len(combined)
        or sum(len(v.encode()) for v in combined.values()) > 500000
    ):
        raise Stop("Patch conflicts with the app or exceeds the total snapshot limit.")
    write(root / ".sivs/snapshots" / (expected + ".json"), before)
    if len({k.casefold() for k in paths}) != len(paths):
        raise Stop("Conflicting app paths")
    for name, path in paths.items():
        write(path, files[name])
