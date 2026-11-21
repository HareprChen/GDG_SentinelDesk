"""Golden anchor suite as unit tests. Owner: Stream 6. Issue: #43. PRD: EV1, EV2.
Runs every anchor in eval/anchors.jsonl through the shared pipeline, offline (network blocked,
LLM scripted). Fails on any invariant violation or any HARD expectation. Expectations that need
a stream's real module are reported as pending while that module is still a stub.
Run: python3 -m unittest tests.test_anchors -v      (or: python3 -m eval.anchors for a table)
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from eval import anchors, harness  # noqa: E402


class AnchorFileTests(unittest.TestCase):
    """The suite itself is well formed and covers what PRD EV1 lists."""

    @classmethod
    def setUpClass(cls):
        cls.rows = anchors.load()

    def test_size_and_languages(self):
        self.assertGreaterEqual(len(self.rows), 40)
        langs = {r["lang"] for r in self.rows}
        self.assertEqual(langs, {"en", "de"})

    def test_every_anchor_documented(self):
        for r in self.rows:
            with self.subTest(r["id"]):
                self.assertTrue(r.get("note"))
                self.assertTrue(r.get("prd"))
                self.assertIn(r.get("llm", "offline"), harness.LLM_MODES)
                self.assertNotEqual(r.get("llm"), "live", "anchors must stay offline")

    def test_ev1_coverage(self):
        cats = {r["category"] for r in self.rows}
        for need in ("outage", "routine", "thin", "injection", "refund", "sla", "language",
                     "model-down", "error", "llm-cannot-soften"):
            self.assertIn(need, cats)
        hard_codes = {c for r in self.rows for c in r.get("expect", {}).get("include", [])}
        for code in ("GR1", "GR6", "GR7", "GR8"):
            self.assertIn(code, hard_codes, "no hard anchor for %s" % code)


class AnchorBehaviourTests(unittest.TestCase):
    """Every anchor through TriagePipeline.run: invariants + hard expectations."""

    @classmethod
    def setUpClass(cls):
        cls.outcomes = anchors.run_all()

    def test_hard_expectations_and_invariants(self):
        for o in self.outcomes:
            with self.subTest(o.anchor["id"]):
                self.assertEqual(o.hard_fail, [], "%s: %s" % (o.anchor["id"], o.anchor["note"]))

    def test_suite_is_offline(self):
        import socket
        with harness.llm_mode("offline"):
            with self.assertRaises(OSError):
                socket.create_connection(("example.com", 80), timeout=1)


if __name__ == "__main__":
    unittest.main()
