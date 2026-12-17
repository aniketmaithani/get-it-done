import unittest
import json
from unittest.mock import patch
from sivskit import engines


class Adapters(unittest.TestCase):
    @patch.object(engines, "invoke")
    def test_both(self, invoke):
        usage = {"input_tokens": 4, "output_tokens": 2}
        invoke.return_value = json.dumps(
            dict(result="{}", usage=usage, total_cost_usd=0.02)
        )
        self.assertEqual(engines.query("claude", {}, "", 5, 1), ("{}", 6, 0.02))
        self.assertIn("--restricted", invoke.call_args.args[0])
        invoke.return_value = "\n".join(
            map(
                json.dumps,
                [
                    dict(
                        type="item.completed",
                        item=dict(type="agent_message", text="{}"),
                    ),
                    dict(type="turn.completed", usage=usage),
                ],
            )
        )
        self.assertEqual(engines.query("codex", {}, "", 5, 1), ("{}", 6, None))
        self.assertIn("read-only", invoke.call_args.args[0])
