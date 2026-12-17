import tempfile
import unittest
from pathlib import Path
from sivskit.store import Stop, apply, digest, lock, snapshot


class Storage(unittest.TestCase):
    def test_revision_boundary(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            with lock(root):
                with self.assertRaises(Stop), lock(root):
                    pass
                apply(root, {"main.py": "x"}, digest({}))
                before = digest(snapshot(root))
                for target in [
                    "../bad",
                    "/tmp/x",
                    ".env",
                    "lib/../bad",
                    "lib/.git/config",
                    "dist/output",
                    "node_modules/index.js",
                ]:
                    with self.assertRaises(Stop):
                        apply(root, {"other": "ok", target: "bad"}, before)
                with self.assertRaises(Stop):
                    apply(root, {"main.py": "overwrite"}, digest({}))
                self.assertEqual(snapshot(root), {"main.py": "x"})
                (root / "app/bad").symlink_to(root)
                with self.assertRaises(Stop):
                    snapshot(root)
