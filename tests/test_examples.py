"""Replay real artifacts locally. Inject business regressions without calling a model."""

from pathlib import Path
import tempfile
import unittest
from sivskit import intake, quality, store


class Regression(unittest.TestCase):
    def test_examples(self):
        cases = {
            "saas": ("role != ADMIN", "False", 18),
            "consumer": ("if consent is True", "if consent", 23),
            "education": ("return sum(results)", "return len(results)", 30),
        }
        for name, (before, after, count) in cases.items():
            with self.subTest(example=name), tempfile.TemporaryDirectory() as tmp:
                example = Path(__file__).resolve().parents[1] / "examples" / name
                root = Path(tmp).resolve()
                store.write(
                    root / "requirements/incoming/brief.md",
                    (example / "brief.md").read_text(),
                )
                brief = intake.analyse(root)
                files = {
                    f.name: f.read_text()
                    for f in (example / "reference").iterdir()
                    if f.is_file() and not f.name.startswith(".")
                }
                original = files["product.py"]
                files["product.py"] = original.replace(before, after)
                self.assertNotEqual(files["product.py"], original)
                result = quality.check(files, brief)
                self.assertFalse(result["valid"])
                self.assertTrue(result["run"]["failed"])
                files["product.py"] = original
                result = quality.check(files, brief)
                self.assertTrue(result["valid"], result["reasons"])
                self.assertEqual(len(result["run"]["passed"]), count)
