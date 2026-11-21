"""Tests for the two-phase holdout evaluation (eval/run_e2e.py). Owner: Stream 6. Issues: #6, #36.
Uses a tiny synthetic holdout, never the real file. Offline.
Run: python3 -m unittest tests.test_run_e2e -v
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from eval import run_e2e  # noqa: E402
from src import pipeline  # noqa: E402

ROWS = [
    {"ticket_id": "TKT-90001", "subject": "Outage", "body": "Full outage of the VPN for everyone."},
    {"ticket_id": "TKT-90002", "subject": None, "body": "Please reset my password. Thanks a lot."},
    {"ticket_id": "TKT-90003", "subject": "", "body": "help"},
    {"ticket_id": "TKT-90004", "subject": "Refund", "body": "I want a refund for last month."},
]
LABELS = {
    "TKT-90001": {"type": "Incident", "queue": "Technical Support", "priority": "high"},
    "TKT-90002": {"type": "Request", "queue": "Technical Support", "priority": "medium"},
    "TKT-90003": {"type": "Request", "queue": "IT Support", "priority": "low"},
    "TKT-90004": {"type": "Request", "queue": "Billing and Payments", "priority": "high"},
}


class MetricTests(unittest.TestCase):
    def test_macro_f1(self):
        self.assertAlmostEqual(run_e2e.macro_f1(list("aabb"), list("aabb")), 1.0)
        # a: P=1/2 R=1/2 F=.5 ; b: P=1/2 R=1/2 F=.5
        self.assertAlmostEqual(run_e2e.macro_f1(list("abab"), list("aabb")), 0.5)

    def test_recall_always_has_flag_rate(self):
        r = run_e2e.recall_at_flag([True, True, False, False], [True, False, False, False])
        self.assertEqual((r["recall"], r["flag_rate"], r["precision"]), (1.0, 0.5, 0.5))
        line = run_e2e.fmt_recall("x", r)
        self.assertIn("flag rate", line)

    def test_reliability_and_ece(self):
        r = run_e2e.reliability([0.95, 0.95, 0.15, 0.15], [True, True, False, False])
        self.assertAlmostEqual(r["ece"], 0.1)
        self.assertAlmostEqual(r["top_minus_bottom"], 1.0)

    def test_drop_first_sentence(self):
        self.assertEqual(run_e2e.drop_first_sentence("Hello team. VPN is down."), "VPN is down.")
        self.assertEqual(run_e2e.drop_first_sentence("no stop here"), "no stop here")
        self.assertEqual(run_e2e.drop_first_sentence(None), "")


class TwoPhaseTests(unittest.TestCase):
    def setUp(self):
        self.out = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.out, ignore_errors=True)

    def test_predict_refuses_label_columns(self):
        bad = [dict(ROWS[0], priority="high")]
        with self.assertRaises(run_e2e.LeakageError):
            run_e2e.predict(self.out, rows=bad)

    def test_holdout_inputs_refuses_label_columns(self):
        with mock.patch.object(run_e2e.data, "load_split",
                               return_value=([], [dict(ROWS[0], answer="x")])):
            with self.assertRaises(run_e2e.LeakageError):
                run_e2e.holdout_inputs()

    def test_score_refuses_before_predict(self):
        with self.assertRaises(run_e2e.LeakageError):
            run_e2e.score(self.out, labels=LABELS)

    def test_live_needs_approval(self):
        with self.assertRaises(SystemExit):
            run_e2e.predict(self.out, rows=ROWS, llm="live")

    def test_predict_uses_the_console_pipeline(self):
        """NFR-14 / #36: predictions come from TriagePipeline.run, the console's entry point."""
        real = pipeline.TriagePipeline.run
        with mock.patch.object(pipeline.TriagePipeline, "run", autospec=True,
                               side_effect=real) as spy:
            run_e2e.predict(self.out, rows=ROWS, template_test=False)
        self.assertEqual(spy.call_count, len(ROWS))

    def test_end_to_end_report(self):
        man = run_e2e.predict(self.out, rows=ROWS)
        self.assertFalse(man["labels_read"])
        rep = run_e2e.score(self.out, labels=LABELS)
        for key in ("macro_f1", "g2", "escalation_share", "reliability", "slices",
                    "template_removal", "invariants", "latency_ms", "queue_top_confusions"):
            self.assertIn(key, rep)
        self.assertEqual(rep["g2"]["gr1"]["n_critical"], 1)
        self.assertEqual(rep["g2"]["gr1"]["recall"], 1.0)    # stub catches "outage"
        self.assertTrue(rep["manifest"]["labels_read"])
        self.assertEqual(rep["invariants"]["rows_with_violation"], 0)
        with open(os.path.join(self.out, "report.md"), encoding="utf-8") as fh:
            md = fh.read()
        self.assertIn(rep["caveat"], md)
        for line in md.splitlines():
            if "recall" in line.lower() and not line.startswith("|"):
                self.assertIn("flag rate", line, line)
        with open(os.path.join(self.out, "report.json"), encoding="utf-8") as fh:
            self.assertEqual(json.load(fh)["n"], len(ROWS))

    def test_score_refuses_missing_labels(self):
        run_e2e.predict(self.out, rows=ROWS, template_test=False)
        with self.assertRaises(run_e2e.LeakageError):
            run_e2e.score(self.out, labels={"TKT-90001": LABELS["TKT-90001"]})


if __name__ == "__main__":
    unittest.main()
