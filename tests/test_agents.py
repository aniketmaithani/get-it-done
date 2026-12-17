import json
import tomllib
import unittest
from agents.sync import ROOT, definitions


class Definitions(unittest.TestCase):
    def test_generated_files(self):
        items = dict(definitions())
        for filename, content in items.items():
            self.assertEqual((ROOT / filename).read_text(), content, filename)
            if filename.endswith(".toml"):
                self.assertEqual(tomllib.loads(content)["sandbox_mode"], "read-only")
        for folder in [".claude/agents", ".claude/skills", ".codex/agents"]:
            self.assertEqual(
                {
                    f.relative_to(ROOT).as_posix()
                    for f in (ROOT / folder).rglob("*")
                    if f.is_file() and f.name != ".DS_Store"
                },
                {f for f in items if f.startswith(folder + "/")},
            )
        self.assertEqual(
            json.loads((ROOT / ".claude/settings.json").read_text())["attribution"][
                "commit"
            ],
            "",
        )
