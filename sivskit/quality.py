"""Run generated acceptance tests in a disposable, offline copy. No host fallback."""

import ast
import json
from pathlib import Path
import shutil
import sys
import tempfile
from .engines import invoke
from .store import Stop, digest, write, now, app_path

WEIGHTS = {
    "requirements": 20,
    "correctness": 20,
    "security": 15,
    "reliability": 10,
    "qa": 10,
    "ux": 10,
    "performance": 5,
    "observe": 5,
    "maintainability": 5,
}
CONTRACT = """Deliver a usable product and README.md in app. Return paths relative to app, never prefix app/. Provide root test_*.py stdlib unittest acceptance tests with unique test method names, assertions and real imports. These run in a temporary offline directory, Python without third-party packages, with no network. Test business behaviour and regressions. Include tests for applicable production concerns. Include sivs.json with exact shape {"requirements":{"REQ-id":{"files":["product.py"],"tests":["test_login"]}},"checks":{"security":["test_access_denied"],"reliability":["test_error"],"ux":"N/A: headless command only","performance":["test_bounded"],"observe":["test_metrics"],"maintainability":["test_contract"]}}. Every requirement must reference existing implementation files and passing tests by exact method name. Include all six checks. Only ux, performance and observe may instead be N/A: plus a clear justification if truly irrelevant. No fake evidence. Do not weaken existing tests. No paid services, deploys or external writes. For UIs include responsive layouts, accessible names and interaction tests. For other stacks use Python acceptance adapters and document extra build prerequisites."""
RUN = """import sys,unittest,json,io,os
sys.path.insert(0,os.getcwd())
suite=unittest.defaultTestLoader.discover('.',pattern='test_*.py')
class Result(unittest.TextTestResult):
 def addSuccess(self,test):
  passed.append(test.id().split('.')[-1])
  super().addSuccess(test)
passed=[]
res=unittest.TextTestRunner(stream=io.StringIO(),resultclass=Result).run(suite)
print(json.dumps(dict(passed=passed,failed=[t.id()+' '+s[-750:] for t,s in res.failures+res.errors],skipped=[str(t) for t,s in res.skipped],ok=res.wasSuccessful())))
"""


def sandbox(path, program):
    py = [sys.executable, "-I", "-S", "-B", "-c", program]
    if sys.platform == "darwin" and shutil.which("sandbox-exec"):
        locations = [
            str(path),
            "/usr",
            "/bin",
            "/System",
            "/Library/Frameworks",
            "/opt/homebrew/Cellar",
            "/opt/homebrew/opt",
            str(Path(sys.base_prefix).resolve()),
            "/private/etc",
            "/dev",
        ]
        profile = (
            '(version 1)(deny default)(allow process-exec process-fork sysctl-read mach-lookup file-read-metadata)(allow file-read* (literal "/") '
            + "".join("(subpath " + json.dumps(x) + ")" for x in locations)
            + ")(allow file-write* (subpath "
            + json.dumps(str(path))
            + ')(literal "/dev/null"))'
        )
        return ["sandbox-exec", "-p", profile] + py
    if sys.platform.startswith("linux") and shutil.which("bwrap"):
        flags = [
            "bwrap",
            "--unshare-all",
            "--die-with-parent",
            "--new-session",
            "--proc",
            "/proc",
            "--dev",
            "/dev",
            "--tmpfs",
            "/tmp",
        ]
        for lib in ("/usr", "/lib", "/lib64", "/bin", sys.base_prefix):
            if Path(lib).exists():
                flags += ["--ro-bind", lib, lib]
        return flags + ["--bind", str(path), "/work", "--chdir", "/work"] + py
    raise Stop(
        "Isolated test runner unavailable. Use macOS sandbox-exec or Linux bubblewrap with user namespaces."
    )


def run_offline(files, timeout, program):
    with tempfile.TemporaryDirectory(prefix="sivs-qa-") as temp:
        work = Path(temp).resolve()
        for name, text in files.items():
            app_path(work, name)
            write(work / name, text)
        out = invoke(
            sandbox(work, program),
            work,
            "",
            timeout,
            {
                "PATH": "/usr/bin:/bin:/usr/local/bin",
                "HOME": str(work) if sys.platform == "darwin" else "/work",
                "TMPDIR": str(work) if sys.platform == "darwin" else "/tmp",
                "LANG": "C.UTF-8",
            },
        )
        if not out.strip():
            raise Stop("No test evidence produced")
        return out


def check(files, brief, timeout=60):
    reasons = []
    try:
        manifest = json.loads(files.get("sivs.json", "{}"))
        if not isinstance(manifest, dict):
            raise ValueError("expected object")
    except ValueError:
        manifest = {}
        reasons.append("Invalid sivs.json")
    declared = test_names(files, reasons)
    run = (
        json.loads(run_offline(files, timeout, RUN).splitlines()[-1])
        if declared
        else dict(
            passed=[],
            failed=["No discoverable tests with assertions"],
            skipped=[],
            ok=False,
        )
    )
    valid = declared.intersection(run["passed"])

    def covered(tests):
        return (
            isinstance(tests, list)
            and bool(tests)
            and all(isinstance(t, str) and t in valid for t in tests)
        )

    ok = bool(valid) and run["ok"] and not run["failed"] and not run["skipped"]
    reasons.extend(run["failed"] + run["skipped"])
    actual = {}
    mapping = manifest.get("requirements", {})
    for item in brief["requirements"]:
        key = item["id"]
        ref = mapping.get(key) if isinstance(mapping, dict) else None
        if (
            not isinstance(ref, dict)
            or not covered(ref.get("tests"))
            or not isinstance(ref.get("files"), list)
            or not ref["files"]
            or not all(
                isinstance(f, str)
                and f in files
                and files[f].strip()
                and not f.startswith("test_")
                and not f.endswith((".md", "sivs.json"))
                for f in ref["files"]
            )
        ):
            reasons.append("Missing passing tests or source mapping for " + key)
        else:
            actual[key] = ref
    checks = manifest.get("checks", {})
    status = dict(
        requirements=bool(actual) and len(actual) == len(brief["requirements"]),
        correctness=ok,
        qa=ok and bool(declared) and declared <= valid,
    )
    waived = {}
    for key in WEIGHTS.keys() - status.keys():
        v = checks.get(key) if isinstance(checks, dict) else None
        if (
            key in ("ux", "performance", "observe")
            and isinstance(v, str)
            and v.startswith("N/A: ")
            and len(v) > 17
        ):
            waived[key] = v
            status[key] = None
        else:
            status[key] = covered(v)
    reasons.extend("Unverified " + k for k, v in status.items() if v is False)
    if not files.get("README.md", "").strip():
        reasons.append("Missing app/README.md")
    score = round(
        100
        * sum(w for k, w in WEIGHTS.items() if status[k])
        / sum(w for k, w in WEIGHTS.items() if k not in waived),
        1,
    )
    return dict(
        at=now(),
        source=digest(files),
        fingerprint=brief["fingerprint"],
        score=score,
        valid=not reasons,
        reasons=reasons,
        dimensions=status,
        exceptions=waived,
        trace=actual,
        run=run,
    )


def test_names(files, reasons=None):
    declared = set()
    for k, v in files.items():
        if isinstance(v, str) and k.startswith("test_") and k.endswith(".py"):
            try:
                methods = ast.walk(ast.parse(v))
            except SyntaxError:
                continue
            for m in methods:
                if isinstance(
                    m, (ast.FunctionDef, ast.AsyncFunctionDef)
                ) and m.name.startswith("test_"):
                    if m.name in declared and reasons is not None:
                        reasons.append("Duplicate test " + m.name)
                    if any(
                        isinstance(x, ast.Assert)
                        or isinstance(x, ast.Attribute)
                        and x.attr.startswith("assert")
                        for x in ast.walk(m)
                    ):
                        declared.add(m.name)
    return declared
