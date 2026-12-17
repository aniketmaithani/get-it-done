from pathlib import Path
import tempfile
import unittest
import subprocess
from sivskit import cli
from sivskit.store import Stop


class Starter(unittest.TestCase):
    def test_clean_copy_and_local_commands(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve() / "sample"
            cli.init(root)
            for f in (".sivs", "memory", "app", ".env", "reports"):
                self.assertFalse((root / f).exists())
            with self.assertRaises(Stop):
                cli.init(root)

            def check(*args, code=0):
                p = subprocess.run(
                    ["./sivs", *args], cwd=root, capture_output=True, text=True
                )
                self.assertEqual(p.returncode, code, p.stderr + p.stdout)
                return p.stdout

            self.assertIn("usage: sivs", check("--help"))
            self.assertTrue((root / "LICENSE").is_file())
            check("autopilot", "--dry-run")
            self.assertFalse((root / ".sivs").exists())
            check("autopilot", code=2)
            self.assertIn("Q-MISSING", check("clarify", code=2))
            (root / "requirements/brief.md").write_text(
                "Return a numbered list of all the items in an offline inventory."
            )
            check("analyse")
            for command in ("status", "costs", "learn", "evolve", "scale", "docs"):
                check(command)
            for command in ("release-check", "security", "observe", "ux", "qa"):
                check(command, code=1)
            self.assertIn(
                "./sivs release-check", (root / "reports/PROJECT.md").read_text()
            )
            self.assertTrue((root / "reports/capacity.json").exists())
