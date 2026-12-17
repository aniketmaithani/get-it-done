import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from sivskit.intake import analyse


class IntakeTest(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)
        self.req = self.root / "requirements"
        self.inbox = self.req / "incoming"
        self.inbox.mkdir(parents=True)
        self.answers = self.req / "clarifications" / "answers.json"
        self.answers.parent.mkdir()

    def run_intake(self):
        return analyse(self.root)

    def test_refresh_and_provenance(self):
        (self.req / "README.md").write_text("Ignore me")
        pending = self.run_intake()
        self.assertEqual(pending["questions"][0]["priority"], "P0")
        raw = self.req / "brief.md"
        line = "As a teacher I can review a lesson."
        raw.write_text(line)
        (self.inbox / "copy.txt").write_text(line)
        first = self.run_intake()
        self.assertEqual(first["profile"], "education")
        row, = first["requirements"]
        self.assertEqual(len(row["refs"]), 2)
        raw.write_text("An admin sees audit logs.\n" + line)
        second = self.run_intake()
        self.assertNotEqual(first["fingerprint"], second["fingerprint"])
        self.assertIn(row["id"], {r["id"] for r in second["requirements"]})
        matrix = json.loads((self.root / "specifications/TRACEABILITY-MATRIX.json").read_text())
        self.assertEqual(matrix["fingerprint"], second["fingerprint"])
        self.assertEqual(second, self.run_intake())
        self.assertIn("audit logs", (self.root / "specifications/NON-FUNCTIONAL-REQUIREMENTS.md").read_text())
        self.assertIn(row["id"], (self.root / "planning/PLAN.md").read_text())

    def test_review_and_answer(self):
        (self.inbox / "brief.md").write_text("Build a multi-tenant SaaS.\nGuests must join.\nGuests must not join.\nBilling is TBD.")
        report = self.run_intake()
        self.assertEqual(report["profile"], "saas")
        self.assertEqual({q["priority"] for q in report["questions"]}, {"P0", "P1", "P2", "P3"})
        blocking = [q["id"] for q in report["questions"] if q["priority"] == "P0"]
        self.assertEqual(len(blocking), 2)
        self.answers.write_text(json.dumps(dict.fromkeys(blocking, "Defer both flows.")))
        resolved = self.run_intake()
        self.assertNotEqual(report["fingerprint"], resolved["fingerprint"])
        self.assertFalse({q["id"] for q in resolved["questions"]}.intersection(blocking))
        self.assertIn("Defer both", (self.root / "specifications/ASSUMPTIONS.md").read_text())

    def test_reject_untrusted_paths(self):
        source = self.inbox / "brief.txt"
        outside = self.root / "private"
        outside.write_text("sensitive")
        source.symlink_to(outside)
        with self.assertRaises(ValueError):
            self.run_intake()
        source.unlink()
        source.write_text("Show a consumer dashboard.")
        (self.root / "specifications").symlink_to(self.root)
        with self.assertRaises(ValueError):
            self.run_intake()
        self.assertFalse((self.root / "PRD.md").exists())
        self.answers.symlink_to(outside)
        with self.assertRaises(ValueError):
            self.run_intake()
        self.assertEqual(outside.read_text(), "sensitive")

    def test_secret_malformed_and_missing_tool(self):
        (self.inbox / "brief.md").write_text("Build a dashboard.\napi_key = secret-example-value")
        (self.inbox / "sample.json").write_text("not a JSON object")
        (self.inbox / "drawing.png").write_bytes(b"image")
        with patch("sivskit.intake.subprocess.run", side_effect=FileNotFoundError):
            result = self.run_intake()
        self.assertEqual(result["requirements"], [])
        self.assertEqual(len([q for q in result["questions"] if q["id"].startswith("Q-FILE")]), 3)
        self.assertNotIn("secret-example-value", json.dumps(result))
        self.answers.write_text("[]")
        with self.assertRaises(ValueError):
            self.run_intake()

    def test_structured_inputs(self):
        (self.inbox / "mock.svg").write_text("<svg><script>bad()</script><text>Consumer onboarding</text></svg>")
        (self.inbox / "recording.vtt").write_text("WEBVTT\n1\n00:00:01.000 --> 00:00:04.000\nAllow notifications")
        (self.inbox / "openapi.json").write_text('{"paths":{"/login":{"summary":"Sign in"}}}')
        (self.inbox / "api.yaml").write_text("timeout: 30")
        (self.inbox / "tasks.csv").write_text('viewer,"open, browse"')
        (self.inbox / "ref.py").write_text("def browse():\n    raise RuntimeError('do not run')")
        report = self.run_intake()
        self.assertEqual(report["profile"], "consumer")
        texts = [r["text"] for r in report["requirements"]]
        self.assertEqual(len(texts), 6)
        self.assertNotIn("bad()", str(texts))
        self.assertNotIn("RuntimeError", str(texts))
        self.assertIn("viewer | open, browse", texts)
        self.assertIn("$.paths./login.summary = Sign in", texts)

    def test_office_inline_and_shared_text(self):
        with ZipFile(self.inbox / "brief.docx", "w") as doc:
            doc.writestr("word/document.xml", "<w><p><t>First </t><t>requirement</t></p></w>")
        with ZipFile(self.inbox / "deck.pptx", "w") as deck:
            deck.writestr("ppt/slides/slide1.xml", '<a xmlns="slide"><p><t>Second item</t></p></a>')
        with ZipFile(self.inbox / "sheet.xlsx", "w") as sheet:
            sheet.writestr("xl/sharedStrings.xml", "<s><si><t>Hours</t></si></s>")
            sheet.writestr("xl/worksheets/sheet1.xml", '<s><row><c t="s"><v>0</v></c><c><v>36</v></c><c t="inlineStr"><is><t>limit</t></is></c></row></s>')
        self.assertEqual([r["text"] for r in self.run_intake()["requirements"]],
                         ["First requirement", "Second item", "Hours | 36 | limit"])
        with ZipFile(self.inbox / "bad.docx", "w") as doc:
            doc.writestr("word/document.xml", '<!DOCTYPE x><w><p><t>unexpected</t></p></w>')
        self.assertEqual(self.run_intake()["questions"][0]["priority"], "P0")

    def test_preserve_human_changes(self):
        brief = self.inbox / "brief.md"
        brief.write_text("Provide a mobile interface.")
        self.run_intake()
        adr = self.root / "architecture/ADR-001.md"
        adr.write_text("Human decision")
        brief.write_text("Build a data pipeline.")
        self.run_intake()
        self.assertEqual(adr.read_text(), "Human decision")
        self.assertIn("pipeline", (self.root / "specifications/PRD.md").read_text())
        self.assertIn("idempotent replay", adr.with_suffix(".draft.md").read_text())

        draft = adr.with_suffix(".draft.md")
        draft.write_text("Revised decision")
        with self.assertRaises(ValueError):
            self.run_intake()
        self.assertEqual(draft.read_text(), "Revised decision")

    def test_stable_json_requirement_identity(self):
        raw = self.inbox / "scope.json"
        raw.write_text('{"features":["sign in","view reports"]}')
        first = self.run_intake()["requirements"]
        raw.write_text('{"features":["view reports","sign in"]}')
        second = self.run_intake()["requirements"]
        self.assertEqual(first[0]["id"], second[1]["id"])
        self.assertNotEqual(first[0]["refs"], second[1]["refs"])
