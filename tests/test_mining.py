import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sivskit.mining import inventory


class Mining(unittest.TestCase):
    def test_private_data_and_generated_code_do_not_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in (
                "example/.env",
                "example/backend/test_ledger.py",
                "example/backend/migrations/0001.py",
                "example/package.json",
                "example/.claude/skills/feature/SKILL.md",
                "example/.claude/worktrees/a/app.ts",
                "example/node_modules/repeat/index.js",
                "example/build/main.js",
                "example/bundle.min.js",
                "other/keys/secret.py",
                "web/a.tsx",
            ):
                file = root / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text("private-value")
            (root / "loop").symlink_to(root, target_is_directory=True)
            result = inventory(root)
            self.assertEqual(result["counts"]["families_with_code"], 2)
            self.assertEqual(result["counts"]["migration_files"], 1)
            self.assertEqual(result["counts"]["test_files"], 1)
            self.assertEqual(result["source_files"], {"python": 2, "web": 1})
            self.assertEqual(result["markers"], {"package.json": 1, "skill.md": 1})
            self.assertNotIn("private-value", json.dumps(result))
            self.assertNotIn("example", json.dumps(result))
            self.assertNotIn(tmp, json.dumps(result))
            self.assertEqual(
                inventory(root, max_entries=1)["counts"]["budget_exhausted"], 1
            )
            self.assertEqual(
                inventory(root, max_seconds=0)["counts"]["budget_exhausted"], 1
            )

    def test_git_queries_stay_local_and_output_only_counts(self):
        def run(argv, **kw):
            self.assertEqual(kw["env"]["GIT_ALLOW_PROTOCOL"], "")
            self.assertLessEqual(kw["timeout"], 2)
            if "for-each-ref" in argv:
                return b"x\n"
            return b"debug-identifier\n"

        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / ".git").mkdir()
            with patch.object(subprocess, "check_output", side_effect=run):
                data = inventory(tmp)
            self.assertEqual(data["counts"]["local_branches"], 1)
            self.assertEqual(data["counts"]["recent_commits"], 1)
            self.assertEqual(data["commit_signals"]["quality"], 1)
            self.assertNotIn("debug-identifier", json.dumps(data))
            with patch.object(subprocess, "check_output", side_effect=OSError()):
                self.assertEqual(inventory(tmp)["counts"]["git_errors"], 1)

    def test_knowledge_references_and_recommendations(self):
        base = Path(__file__).resolve().parents[1] / "knowledge"
        lessons = json.loads((base / "evidence-index.json").read_text())["lessons"]
        self.assertTrue(lessons)
        self.assertEqual(len({r["id"] for r in lessons}), len(lessons))
        for r in lessons:
            self.assertRegex(r["topic"], "^[a-z-]+$")
            topic = (base / (r["topic"] + ".md")).read_text()
            self.assertRegex(r["id"], r"^SIVS-[0-9]{3}$")
            self.assertNotIn("source", r)
            self.assertNotIn("**Observed** in", topic)
            for field in (
                "id",
                "title",
                "observation",
                "root_cause",
                "prevention",
                "verification",
            ):
                self.assertTrue(r[field])
                self.assertIn(r[field], topic)
            self.assertIn(r["applicability"].lower(), topic)
            self.assertTrue(r["context"])
