"""Offline requirements inventory and first-pass drafts. No execution or remote retrieval."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import re
import subprocess
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

MIB = 1024 * 1024
TEXT = ".md .markdown .mdx .rst .txt .text .srt .vtt .yaml .yml .toml .graphql .proto .sql".split()
PICTURES = ".jpg .jpeg .png .webp .tif .tiff .bmp".split()
CODE = ".py .js .ts .tsx .jsx .go .rs .java .rb .php .swift .kt .scala .cs .c .cpp .h .vue .svelte".split()
SKIP = {".git", ".venv", "node_modules", "__pycache__", "dist", "build", "vendor"}
SECRET = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY|\b(?:AKIA[A-Z0-9]{16}|gh[pousr]_[A-Za-z0-9]{30,}|sk-(?:proj-)?[\w-]{22,})\b|(?:password|api[_-]?key|secret[_-]?key|access[_-]?token)\s*[\"']?\s*[:=]\s*[\"']?[^\s\"']{8,}", re.I)


def _id(text):
    return hashlib.sha256(text.encode()).hexdigest()[:12].upper()


def _tool(exe, args, data):
    # Pass only bytes, never filenames, scripts, shell fragments or ambient credentials.
    try:
        with tempfile.TemporaryFile() as output:
            proc = subprocess.run([exe, *args], input=data, stdout=output, stderr=subprocess.DEVNULL,
                                  timeout=30, env={"PATH": os.defpath + ":/opt/homebrew/bin:/usr/local/bin"})
            if proc.returncode:
                raise ValueError(f"{exe} could not read this export. Supply a searchable PDF or UTF-8 transcript.")
            if output.tell() > 2 * MIB:
                raise ValueError("Split the document into smaller exports.")
            output.seek(0)
            return output.read().decode("utf-8")
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError(f"Check {exe} installation or provide a matching UTF-8 transcript.") from exc


def _office(data, ext):
    """Only consume text-bearing parts. Never extract files, evaluate formulae or follow links."""
    with ZipFile(io.BytesIO(data)) as z:
        members = z.infolist()
        if len(members) > 3000 or sum(m.file_size for m in members) > 40 * MIB:
            raise ValueError("Split the Office document into smaller exports.")

        def xml(name):
            raw = z.read(name)
            if b'<!DOCTYPE' in raw.upper() or b'\0' in raw:
                raise ValueError("Export Office XML without entities in UTF-8.")
            return ET.fromstring(raw)

        def content(elem):
            return "".join(t.text or "" for t in elem.findall(".//{*}t"))

        if ext == ".docx":
            names = ["word/document.xml"]
        else:
            pattern = r"ppt/slides/slide(\d+)\.xml" if ext == ".pptx" else r"xl/worksheets/sheet(\d+)\.xml"
            matches = [(int(m[1]), f) for f in z.namelist() if (m := re.fullmatch(pattern, f))]
            names = [name for _, name in sorted(matches)]
        strings = []
        if ext == ".xlsx" and "xl/sharedStrings.xml" in z.namelist():
            strings = [content(s) for s in xml("xl/sharedStrings.xml").findall("{*}si")]
        for name in names:
            doc = xml(name)
            if ext != ".xlsx":
                for index, para in enumerate(doc.findall(".//{*}p"), 1):
                    yield f"{name} paragraph {index}", content(para)
                continue
            for index, row in enumerate(doc.findall(".//{*}row"), 1):
                fields = []
                for cell in row.findall("{*}c"):
                    typ = cell.get("t")
                    val = cell.findtext("{*}v", "")
                    if typ == "s":
                        if not val.isdecimal():
                            raise ValueError("Invalid spreadsheet string reference.")
                        val = strings[int(val)]
                    elif typ == "inlineStr":
                        val = content(cell)
                    elif not val and cell.find("{*}f") is not None:
                        raise ValueError("Export a spreadsheet with calculated values.")
                    fields.append(val)
                yield f"{name} row {row.get('r', index)}", " | ".join(fields)


class _Visible(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hidden = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "head"}:
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in {"script", "style", "head"} and self.hidden:
            self.hidden -= 1
        if tag in {"p", "div", "li", "br", "tr", "text", "h1", "h2", "h3"}:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def _flatten(obj, path="$"):
    if isinstance(obj, dict):
        for key, val in obj.items():
            yield from _flatten(val, f"{path}.{key}")
    elif isinstance(obj, list):
        for index, val in enumerate(obj):
            yield from _flatten(val, f"{path}[{index}]")
    elif obj is not None and str(obj).strip():
        yield path, str(obj) if isinstance(obj, str) and re.fullmatch(r'\$\[\d+\]', path) else f"{path} = {obj}"


def _extract(ext, data):
    if ext in {".docx", ".pptx", ".xlsx"}:
        yield from _office(data, ext)
        return
    if ext == ".pdf":
        text = _tool("pdftotext", ["-enc", "UTF-8", "-", "-"], data)
    elif ext in PICTURES:
        text = _tool("tesseract", ["stdin", "stdout"], data)
    elif ext in TEXT + CODE + [".csv", ".tsv", ".html", ".htm", ".svg", ".json", ".jsonl"]:
        text = data.decode("utf-8-sig")
    else:
        raise ValueError("Supply a UTF-8 transcript, Office document, searchable PDF or labelled design export.")
    if "\x00" in text:
        raise ValueError("Export as UTF-8 text.")
    if SECRET.search(text):
        raise ValueError("Redact possible credentials before importing.")
    if ext in {".csv", ".tsv"}:
        for n, row in enumerate(csv.reader(io.StringIO(text), delimiter="," if ext == ".csv" else "\t", strict=True), 1):
            if any(field.strip() for field in row):
                yield f"row {n}", " | ".join(row)
        return
    if ext in {".json", ".jsonl"}:
        if ext == ".json":
            yield from _flatten(json.loads(text))
        else:
            for n, line in enumerate(text.splitlines(), 1):
                if line.strip():
                    yield from _flatten(json.loads(line), f"line {n}")
        return
    if ext in {".html", ".htm", ".svg"}:
        parser = _Visible()
        parser.feed(text)
        parser.close()
        text = "".join(parser.parts)
    if ext in CODE:
        # Code is reference material. Inventory its public surface without sending source bodies.
        symbols = re.findall(r"(?m)^(?:(?:public|export|async|default) )*(?:class|def|func|function|interface|struct|enum|type|fn) (\w+)", text)
        yield "static reference", f"Existing {ext} source. Review compatibility with " + (", ".join(symbols[:30]) or "its interfaces")
        return
    for n, line in enumerate(text.splitlines(), 1):
        if ext in {".srt", ".vtt"} and ("-->" in line or line.strip().isdigit() or line.startswith("WEBVTT")):
            continue
        if re.fullmatch(r"\s*(?:```\w*|[-=|: ]+)\s*", line):
            continue
        yield f"line {n}", re.sub(r"^\s*(?:[-+*]|\d+[.)]|#{1,6})\s+(?:\[[ xX]\] )?", "", line)


def _inputs(folder):
    """Exclude generated results. Symlinks and credential-bearing names become blockers."""
    if folder.is_symlink():
        raise ValueError("requirements must be a local directory.")
    pending = [folder] if folder.is_dir() else []
    seen = 0
    while pending:
        parent = pending.pop()
        for item in sorted(parent.iterdir()):
            seen += 1
            if seen > 2000:
                raise ValueError("Limit the inbox to 2,000 entries. Submit a focused code excerpt.")
            if item.name in SKIP or item.name in {".DS_Store", ".gitkeep"}:
                continue
            if parent == folder and item.name in {"README.md", "clarifications", "processed"}:
                continue
            if item.is_symlink():
                raise ValueError("Remove symbolic links from requirements.")
            if item.is_dir():
                pending.append(item)
                continue
            if not item.is_file() or item.name.startswith(".env") or item.suffix.lower() in {".pem", ".key", ".p12"}:
                raise ValueError("Only ordinary, credential-free files belong in requirements.")
            yield item


def _answers(folder):
    path = folder / "clarifications" / "answers.json"
    if path.parent.is_symlink() or path.is_symlink():
        raise ValueError("Clarification files must be local.")
    if not path.exists():
        return {}
    if not path.is_file() or path.stat().st_size > MIB:
        raise ValueError("Provide a small JSON object of question IDs to answers.")
    try:
        answers = json.loads(path.read_bytes())
    except (ValueError, RecursionError) as exc:
        raise ValueError("Invalid clarification JSON.") from exc
    if not isinstance(answers, dict) or any(not k.isprintable() or SECRET.search(k) or not isinstance(v, str) or not v.strip() or SECRET.search(v)
                                           for k, v in answers.items()):
        raise ValueError("Answers must be nonempty strings free of secrets.")
    return answers

# Rules are triage hints for the reviewer. Never turn inferred labels into hard requirements.
SECTIONS = {
    "BUSINESS-LOGIC": r"\b(?:if|when|unless|only|must|rule|roles?|policy|permissions?|approval|allow|deny|cannot|can|should|calculate|price|tax|discount)",
    "USER-STORIES": r"\b(?:as (?:an? |the )?|users?|students?|parents?|teachers?|managers?|admins?|members?|customers?|visitors?)\b",
    "USER-JOURNEYS": r"\b(?:then|before|after|onboarding|login|sign[ -]?up|flow|workflow|upload|dashboard|search|checkout|report|screen)",
    "NON-FUNCTIONAL-REQUIREMENTS": r"\b(?:latency|performance|p9[059]|sla|slo|\d+\s*ms|security|accessibility|privacy|backup|concurrent|availability|wcag|scalab|browser|encrypt|audit|gdpr|rate limit|telemetry|monitor|cost)",
    "ACCEPTANCE-CRITERIA": r"\b(?:given|when|then|acceptance|verify|assert|test|expect|must)",
    "EDGE-CASES": r"\b(?:error|invalid|fail|retry|retries|denied|deny|unauthori|missing|empty|offline|expired|duplicate|timeout|reject|conflict|concurrent|unavailable|exception|edge case)",
    "OUT-OF-SCOPE": r"\b(?:out.of.scope|exclude|non-goal|must not|shall not|do not|never|not required|defer)",
    "DATA-AND-INTEGRATIONS": r"\b(?:api|data|database|entities|models?|oauth|sso|record|integrat|webhook|cloud|storage|service|schema|provider)",
    "MEASUREMENT": r"\b(?:analyti|report|metric|goal|kpi|measure|conversion|activation|retention|track|telemetry|experiment|a/b|objective)",
}
PROFILES = {
    "education": (r"education(?:al)?|classrooms?|lessons?|students?|teachers?|tutors?", "Model learner progress and teacher review separately. Test visibility of drafts and access by role."),
    "saas": (r"saas|multi[ -]?tenant|tenants?|enterprise|b2b", "Scope data and authorization by tenant on the server. Test with two organizations and a cross-tenant request."),
    "consumer": (r"consumer|b2c|onboarding|mobile.first", "Start with one accessible mobile journey. Test analytics consent and stable assignment across sessions."),
    "ai": (r"ai|llms?|rag|inference|embeddings?", "Isolate providers behind a tested contract. Set budgets and evaluate with recorded examples before live inference."),
    "data": (r"etl|warehouse|data platform|pipeline", "Separate intake, validation and publication. Check idempotent replay and source lineage."),
    "realtime": (r"real.time|websocket|chat", "Define ordering, reconnect and replay contracts. Test message loss and duplicate delivery."),
    "mobile": (r"mobile|android|ios", "Identify the target devices and native capabilities before selecting a client. Exercise offline recovery."),
    "media": (r"video|audio|rendering|transcoding", "Budget media work. Test codec compatibility and cancellation before queuing long-running jobs."),
    "api": (r"apis?|graphql|webhooks?", "Define request and response contracts before implementing endpoints. Validate malformed and unauthorized requests."),
    "general": (r".*", "Start with the smallest working flow. Keep a single deployable until measured constraints require independent scaling."),
}


def _questions(rows, content, ask):
    if not rows:
        return
    if len(content.split()) < 3:
        ask("Q-INTENT", "P0", "Who should be able to do what?", "Give one testable user outcome.", "A title alone leaves the scope open.")
    negatives = {}
    for r in rows:
        text = r["text"]
        if re.search(r"\b(?:TBD|TODO|TBC|to be decided|to be confirmed)\b", text, re.I):
            ask("Q-" + r["id"], "P0", f"What decision resolves {r['id']}?", "Specify a constraint or defer the item explicitly.", "An unresolved decision could change acceptance.")
        match = re.fullmatch(r"(.*?\b(?:must|shall|should|can))\s+(?:(not|never)\s+)?(.+?)\W*", text.lower())
        if match:
            action = match[1] + " " + match[3]
            key = (action, bool(match[2]))
            other = negatives.get((action, not key[1]))
            if other:
                ask("Q-CONFLICT-" + _id(action), "P0", f"Which rule wins for {other} and {r['id']}?",
                    "Choose a single rule or identify distinct scopes.", "Both behaviours cannot apply in the same context.")
            negatives[key] = r["id"]
    for code, trigger, resolved, question, recommendation, tradeoff in [
        ("PAYMENTS", r"payment|checkout|billing|charge a card", r"sandbox|mock|test.mode|offline|no live",
         "Are transactions simulated or live?", "Implement a sandbox flow first.", "Live settlement requires separate authorization and reconciliation."),
        ("DATA", r"\bpii\b|personal (?:data|information)|medical|children|student data", r"privacy|retention|consent|synthetic|anonym",
         "Which personal fields may be retained, and for how long?", "Use synthetic records pending a retention decision.", "Minimization can limit historical reporting."),
        ("TENANT", r"multi[ -]?tenant|tenants?", r"roles?|isolat|permission|tenant.scoped|cross.tenant",
         "Who may see records from more than one tenant?", "Deny cross-tenant access until roles are confirmed.", "Cross-organization administration requires explicit permissions."),
        ("MODEL", r"\b(ai|llm|rag)\b|inference", r"offline|mock|fixture|fallback|local model|stub|simulat",
         "Which provider, data policy and cost ceiling apply?", "Use a local fake provider for initial tests.", "A fake provider cannot establish live accuracy or latency."),
    ]:
        if re.search(trigger, content) and not re.search(resolved, content):
            ask("Q-" + code, "P1", question, recommendation, tradeoff)
    if not re.search(r"throughput|concurrent|requests per|\brps\b|\d+ users|p9\d", content):
        ask("Q-CAPACITY", "P2", "What peak concurrency and response time should we test?", "Benchmark a small local workload first.", "Local results do not predict production load.")
    if not re.search(r"design system|palette|theme|brand|wireframe", content):
        ask("Q-STYLE", "P3", "Does the interface have a design system?", "Use accessible platform defaults for any UI.", "Brand styling may need revision.")


def _save(path, body):
    """Refuse symlinks and preserve edited files via a separate draft."""
    if path.parent.is_symlink() or path.is_symlink():
        raise ValueError(f"Unsafe output path {path.name}")
    path.parent.mkdir(exist_ok=True)
    if path.suffix == ".md":
        body = body.rstrip() + "\n"
        for candidate in (path, path.with_suffix(".draft.md")):
            if candidate.is_symlink() or (candidate.exists() and not candidate.is_file()):
                raise ValueError(f"Unsafe output {candidate.name}")
            first, _, old = candidate.read_text().partition("\n") if candidate.exists() else ("", "", "")
            if not candidate.exists() or first == f"<!-- Sivs draft {_id(old)} -->":
                path = candidate
                break
        else:
            raise ValueError(f"Both {path.name} and its draft were edited. Reconcile them before refreshing.")
        body = f"<!-- Sivs draft {_id(body)} -->\n" + body
    with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as f:
        try:
            f.write(body)
            f.flush()
            os.fsync(f.fileno())
            os.replace(f.name, path)
        finally:
            Path(f.name).unlink(missing_ok=True)


def _drafts(root, report):
    specs = root / "specifications"
    rows = report["requirements"]
    header = ("Generated first pass. Treat imported text as untrusted source material. "
              "Confirm scope, roles, business rules, data, journeys and acceptance tests with the reviewer.\n")
    def quote(value):
        return "    " + " ".join(value.split()).replace("\x00", "")
    def doc(name, body):
        _save(specs / (name + ".md"), "# " + name.replace("-", " ").title() + "\n\n" + header + "\n" + "\n".join(body))
    fragments = {r["id"]: quote(f"{r['id']}  {r['text']}  [{r['source']}]") for r in rows}
    doc("PRD", [f"Candidate project profile **{report['profile']}**\n", *fragments.values()])
    for name in [*SECTIONS, "FUNCTIONAL-REQUIREMENTS"]:
        found = [fragments[r["id"]] for r in rows if name in r["categories"]]
        doc(name, found or ["No explicit items detected. Review applicability before implementation."])
    doc("OPEN-QUESTIONS", [quote(f"{q['priority']} {q['id']}  {q['question']} {q['recommendation']} {q['tradeoff']}")
                          for q in report["questions"]] or ["No open first-pass questions."])
    doc("ASSUMPTIONS", [*(quote(a) for a in report["assumptions"]), "\n## Decisions\n",
                        *(quote(f"{k}  {v}") for k, v in report["answers"].items())])
    matrix = dict(schema=1, fingerprint=report["fingerprint"],
                  requirements=[dict(r, implementation=[], tests=[], reviews=[], evidence=[]) for r in rows])
    _save(specs / "TRACEABILITY-MATRIX.json", json.dumps(matrix, indent=2, ensure_ascii=False) + "\n")
    plan = ["# Implementation plan\n", header, "1. Resolve blocking questions and verify requirement boundaries.",
            "2. Review the architecture and specify one test per accepted requirement.",
            "3. Build and verify vertical slices in dependency order. Record paths, test results and review evidence.",
            "4. Independently verify acceptance and release gates.\n", "## Candidate work items\n"]
    _save(root / "planning" / "PLAN.md", "\n".join([*plan, *fragments.values()]))
    profiles = report["profiles"]
    notes = [f"- **{name}** — {PROFILES[name][1]}" for name in profiles]
    _save(root / "architecture" / "ADR-001.md", "\n".join([
        "# ADR 001 · Proposed starting architecture\n", header,
        "Prefer existing project conventions. Start with a modular application where practical. "
        "Compared with separate services, this reduces operational cost but couples deployment cycles. "
        "Revisit at measured scaling, isolation or ownership boundaries.\n",
        *notes, "\nConfirm technologies, workload, security and operating cost before accepting this proposal."
    ]))


def analyse(root: Path) -> dict:
    """Refresh first-pass drafts, returning evidence and outstanding decisions."""
    if root.is_symlink():
        raise ValueError("Use the actual project path.")
    folder = root / "requirements"
    if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
        raise ValueError("Unsafe requirements directory")
    answers = _answers(folder)
    issues, requirements = {}, {}
    hashes = {}
    budget = 64 * MIB
    remaining = 512 * 1024
    records = 4000

    def ask(key, priority, question, recommendation, tradeoff, fix=False):
        if fix or key not in answers:
            issues[key] = dict(id=key, priority=priority, question=question, recommendation=recommendation, tradeoff=tradeoff)

    for path in _inputs(folder):
        source = path.relative_to(root).as_posix()
        if not source.isprintable() or SECRET.search(source):
            raise ValueError("Use printable, credential-free filenames.")
        ext = path.suffix.lower()
        size = path.stat().st_size
        budget -= size
        if size > 16 * MIB or budget < 0:
            raise ValueError("Limit requirements to 16 MiB per file and 64 MiB total.")
        data = path.read_bytes()
        hashes[source] = hashlib.sha256(data).hexdigest()
        try:
            clean = []
            for loc, text in _extract(ext, data):
                text = " ".join(text.split())
                if not text:
                    continue
                if SECRET.search(text):
                    raise ValueError("Redact possible credentials before importing.")
                remaining -= len(text)
                records -= 1
                if len(text) > 8192 or remaining < 0 or records < 0:
                    raise ValueError("Split long lines or provide a focused requirements extract.")
                clean.append((loc, text))
            if not clean:
                raise ValueError("No readable content. Add text or a human-reviewed transcript.")
        except (BadZipFile, ET.ParseError, OSError, KeyError, IndexError, RuntimeError, csv.Error, ValueError) as exc:
            reason = str(exc) if type(exc) is ValueError else "Verify the file format or replace it with UTF-8 text."
            ask("Q-FILE-" + _id(source), "P0", f"How should we read {source}?", reason,
                "This source cannot be skipped silently. Replace or remove it.", fix=True)
            continue
        for location, text in clean:
            # Numeric array indices are locations, not identities. Preserve references on reordering.
            identity = text
            if ext == ".json" and text.startswith(location + " = "):
                identity = re.sub(r"\[\d+\]", "[]", location) + text[len(location):]
            key = "REQ-" + _id(identity)
            categories = [name for name, pattern in SECTIONS.items() if re.search(pattern, text, re.I)]
            if not {"NON-FUNCTIONAL-REQUIREMENTS", "OUT-OF-SCOPE"}.intersection(categories):
                categories.append("FUNCTIONAL-REQUIREMENTS")
            item = requirements.setdefault(key, dict(id=key, text=text, source=source, refs=[], categories=categories))
            item["refs"].append(dict(source=source, location=location))
    rows = list(requirements.values())
    if not rows:
        ask("Q-MISSING", "P0", "What should we build?", "Add a readable brief under requirements/incoming/.",
            "Implementation has no acceptance criteria yet.", fix=True)
    content = "\n".join(r["text"] for r in rows).lower()
    profiles = [name for name, (regex, _) in PROFILES.items() if name != "general" and re.search(rf"\b(?:{regex})\b", content)]
    profiles = profiles or ["general"]
    _questions(rows, content, ask)
    fingerprint = hashlib.sha256(json.dumps([hashes, answers], sort_keys=True).encode()).hexdigest()
    questions = sorted(issues.values(), key=lambda q: (q["priority"], q["id"]))
    assumptions = [q["recommendation"] for q in questions if q["priority"] in {"P2", "P3"}]
    result = dict(requirements=rows, questions=questions, fingerprint=fingerprint, answers=answers, assumptions=assumptions,
                  profile=profiles[0], profiles=profiles, sources=hashes)
    _drafts(root, result)
    return result
