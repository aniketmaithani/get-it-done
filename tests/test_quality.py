import unittest
import json
from sivskit.quality import check, WEIGHTS


class Checks(unittest.TestCase):
    def test_failure_coverage_and_missing_checks(self):
        manifest = dict(
            requirements={"R": {"files": ["logic.py"], "tests": ["test_result"]}},
            checks={k: ["test_result"] for k in WEIGHTS},
        )
        files = {
            "logic.py": "value=4",
            "README.md": "Run tests",
            "sivs.json": json.dumps(manifest),
            "test_logic.py": "import logic, unittest\nclass Test(unittest.TestCase):\n def test_result(self):self.assertEqual(4,logic.value)",
        }
        brief = {"fingerprint": "source", "requirements": [{"id": "R"}]}
        self.assertTrue(check(files, brief)["valid"])
        files["logic.py"] = "value=1"
        self.assertFalse(check(files, brief)["valid"])
        files["logic.py"] = "value=4"
        manifest["checks"]["security"] = "N/A: should not be accepted"
        files["sivs.json"] = json.dumps(manifest)
        self.assertFalse(check(files, brief)["valid"])
