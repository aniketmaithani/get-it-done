import json
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from pathlib import Path
from sivskit import loop, engines, quality
from sivskit.store import Stop, write, load, read


def options(**overrides):
    return SimpleNamespace(
        **(
            dict(
                engine="codex",
                reviewer=None,
                command="build",
                model=None,
                timeout=25,
                seconds=90,
                calls=8,
                iterations=3,
                tokens=20000,
                budget=1.0,
            )
            | overrides
        )
    )


class Workflow(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name).resolve()
        self.file = self.root / "requirements/incoming/brief.md"
        write(self.file, "Return four as the number of sides of a square.")
        self.brief, self.state = loop.analyse(self.root)
        self.ids = [r["id"] for r in self.brief["requirements"]]
        self.design = dict(
            scope="silent decision",
            architecture="module",
            tasks=["implement"],
            acceptance="four",
            blockers=[],
        )
        self.approve = dict(
            approved=True, summary="inspected", covered=self.ids, findings=[]
        )
        self.files = {
            "product.py": "sides=4",
            "README.md": "Read sides",
            "test_shape.py": "import product,unittest\nclass Test(unittest.TestCase):\n def test_square(self):self.assertEqual(product.sides,4)",
            "sivs.json": json.dumps(
                dict(
                    requirements={
                        i: dict(files=["product.py"], tests=["test_square"])
                        for i in self.ids
                    },
                    checks={k: ["test_square"] for k in quality.WEIGHTS},
                )
            ),
        }
        self.ok = dict(files=self.files, remaining=[])
        self.enterContext(patch.object(engines, "select", return_value="codex"))
        self.query = self.enterContext(patch.object(engines, "query"))

    def run_script(self, *answers, **kw):
        self.query.side_effect = [(json.dumps(a), 20, None) for a in answers]
        return loop.build(self.root, options(**kw))

    def test_isolation_repair_and_stale_approval(self):
        bad = dict(files=self.files | {"product.py": "sides=3"}, remaining=[])
        reject = self.approve | dict(approved=False, findings=["missing docs"])
        s = self.run_script(
            self.design,
            bad,
            self.ok,
            reject,
            dict(files={"README.md": "Use product.sides"}, remaining=[]),
            self.approve,
        )
        self.assertEqual("verified", s["phase"])
        self.assertIn(
            "AssertionError", str(self.query.call_args_list[2].args[1]["failed_checks"])
        )
        packet = self.query.call_args.args[1]
        self.assertNotIn("silent decision", str(packet))
        self.assertNotIn("missing docs", str(packet))
        write(self.root / "app/product.py", "sides=4 # changed")
        self.assertFalse(
            loop.inspect_app(self.root, self.brief, s, options())["releasable"]
        )
        write(self.file, "Return five.")
        brief, new = loop.analyse(self.root)
        self.assertNotIn("design", new)
        self.assertEqual(s["usage"], new["usage"])

    def test_review_cannot_sign_its_own_coverage(self):
        with self.assertRaises(Stop):
            self.run_script(
                self.design, self.ok, self.approve | dict(covered=[]), iterations=1
            )
        self.assertFalse(read(self.root / "reports/quality.json")["releasable"])
        self.assertEqual(
            "verified", self.run_script(self.approve, command="review")["phase"]
        )

    def test_interrupt_and_budget(self):
        with self.assertRaisesRegex(Stop, "budget"):
            self.run_script(self.design, calls=1)
        self.assertEqual(1, load(self.root)["usage"]["calls"])
        self.assertEqual(
            "verified",
            self.run_script(self.ok, self.approve, command="resume")["phase"],
        )

    def test_blockers_and_secret_do_not_reach_provider(self):
        self.file.unlink()
        with self.assertRaises(Stop):
            self.run_script()
        self.assertFalse(self.query.called)
        write(self.file, "Build an offline shape library.")
        write(self.root / "app/product.py", 'password="1234567890"')
        with self.assertRaisesRegex(Stop, "secret"):
            self.run_script(self.design)
        self.assertEqual(1, self.query.call_count)

    def test_repeated_rejection(self):
        bad = dict(files={"product.py": "sides=4"}, remaining=[])
        with self.assertRaisesRegex(Stop, "Repeated"):
            self.run_script(self.design, bad, bad)

    def test_promote_rollback_and_restore(self):
        from sivskit import memory

        first = next((self.root / ".sivs/checkpoints").glob("*.json"))
        bad = dict(files=self.files | {"product.py": "sides=3"}, remaining=[])
        verified = self.run_script(self.design, bad, self.ok, self.approve)
        result = read(self.root / "reports/quality.json")
        (key,) = memory.learn(self.root, result)
        opt = options(approve=key, rollback=None)
        with self.assertRaises(Stop):
            memory.evolve(self.root, opt, result)
        path = self.root / "memory/improvement-proposals" / (key + ".json")
        write(
            path,
            read(path)
            | dict(
                root_cause="Wrong side count",
                prevention="Verify four sides",
                regression_test="test_square",
            ),
        )
        self.assertIn(key, memory.evolve(self.root, opt, result)["active"])
        self.assertIn("Verify four sides", loop.advice(self.root, self.brief))
        self.assertFalse(
            memory.evolve(self.root, options(rollback=key, approve=None))["active"]
        )
        restored = memory.restore(self.root, first.name)
        self.assertEqual(verified["usage"], restored["usage"])
        self.assertIsNone(restored["finished_source"])

    def test_external_evidence_invalidates_prior_review(self):
        state = self.run_script(self.design, self.ok, self.approve)
        write(
            self.root / "reports/verification.json",
            dict(source=state["finished_source"], failed=["clipped text"]),
        )
        self.assertFalse(
            loop.inspect_app(self.root, self.brief, state, options())["releasable"]
        )

    def test_browser_proof_required_and_failures_block(self):
        state = self.run_script(self.design, self.ok, self.approve)
        self.assertFalse(
            loop.inspect_app(self.root, self.brief, state, options(browser=True))[
                "valid"
            ]
        )
        write(
            self.root / "reports/browser.json",
            dict(source=state["finished_source"], failed=["overflow"]),
        )
        report = loop.inspect_app(self.root, self.brief, state, options())
        self.assertIn("overflow", report["reasons"])
        self.assertFalse(report["valid"])
