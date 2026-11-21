"""Tests for the two-phase holdout evaluation (eval/run_e2e.py). Owner: Stream 6. Issues: #6, #36.
Uses a tiny synthetic holdout, never the real file. Offline.
Run: python3 -m unittest tests.test_run_e2e -v
"""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from eval import harness, run_e2e  # noqa: E402
from src import data, generator, pipeline  # noqa: E402

def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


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


def setUpModule():
    from tests.pipeline_fixture import install_pipeline_fixture
    install_pipeline_fixture()


def tearDownModule():
    unittest.doModuleCleanups()


class MetricTests(unittest.TestCase):
    def test_macro_f1(self):
        self.assertAlmostEqual(run_e2e.macro_f1(list("aabb"), list("aabb")), 1.0)
        # a: P=1/2 R=1/2 F=.5 ; b: P=1/2 R=1/2 F=.5
        self.assertAlmostEqual(run_e2e.macro_f1(list("abab"), list("aabb")), 0.5)

    def test_fmt_recall_can_carry_the_total_flag_rate(self):
        r = run_e2e.recall_at_flag([True, False], [True, False])
        self.assertIn("total flag rate 0.700", run_e2e.fmt_recall("GR1", r, 0.7))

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
        self.bars = os.path.join(self.out, "bars_test.json")   # absent unless a test writes it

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
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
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

    # ---- report content ----
    def test_report_banners_counts_and_slices(self):
        run_e2e.predict(self.out, rows=ROWS, bars_path=self.bars)
        rep = run_e2e.score(self.out, labels=LABELS, bars_path=self.bars)
        md = _read(os.path.join(self.out, "report.md"))
        self.assertTrue(md.startswith("# STUB RUN: NOT REAL METRICS"))
        self.assertIn("NO PRE-REGISTERED BARS (Q6): numbers are not judged", md)
        self.assertIn("triaged", md)
        self.assertIn("GR7 escalations", md)
        self.assertIn("low_similarity_half", md)
        self.assertIn("total flag rate", md)
        self.assertEqual(rep["banner"].split(":")[0], "STUB RUN")
        self.assertIn("low_similarity_half", rep["slices"])
        self.assertIn("draft", rep["latency_ms"]["stages"])
        self.assertEqual(rep["manifest"]["n_template_unchanged"], 3)   # one-sentence bodies
        self.assertIn("n_gr7", rep)

    def test_low_similarity_half_uses_median_top_sim(self):
        preds = [dict(ticket_id="TKT-%d" % i, status="Escalate", reasons=["GR3"], top_sim=sim,
                      draft_shown=False, violations=[], total_ms=1.0, timings_ms={})
                 for i, sim in enumerate([0.9, 0.8, 0.3, 0.2])]
        labels = {p["ticket_id"]: LABELS["TKT-90002"] for p in preds}
        rep = run_e2e.score_predictions(preds, labels)
        self.assertEqual(rep["slices"]["low_similarity_half"]["n"], 2)

    def test_predict_row_records_a_raised_violation(self):
        class Boom:
            def run(self, *a, **k):
                raise RuntimeError("boom")
        out = run_e2e.predict_row(ROWS[0], Boom())
        self.assertEqual(out["violations"][0][0], "raised")
        self.assertEqual(out["status"], "Escalate")
        self.assertIn("GR7", out["reasons"])

    # ---- T6: stale / mismatched predictions ----
    def test_t6_stale_template_file_is_removed_and_never_scored(self):
        run_e2e.predict(self.out, rows=ROWS, bars_path=self.bars)
        t = os.path.join(self.out, "predictions_template.jsonl")
        self.assertTrue(os.path.exists(t))
        run_e2e.predict(self.out, rows=ROWS, template_test=False, bars_path=self.bars)
        self.assertFalse(os.path.exists(t))
        rep = run_e2e.score(self.out, labels=LABELS, bars_path=self.bars)
        self.assertNotIn("template_removal", rep)

    def test_t6_template_file_planted_after_the_fact_is_ignored(self):
        run_e2e.predict(self.out, rows=ROWS, template_test=False, bars_path=self.bars)
        shutil.copy(os.path.join(self.out, "predictions.jsonl"),
                    os.path.join(self.out, "predictions_template.jsonl"))
        rep = run_e2e.score(self.out, labels=LABELS, bars_path=self.bars)
        self.assertNotIn("template_removal", rep)

    def test_edited_predictions_are_refused(self):
        run_e2e.predict(self.out, rows=ROWS, template_test=False, bars_path=self.bars)
        path = os.path.join(self.out, "predictions.jsonl")
        lines = _read(path).splitlines()
        rows = [json.loads(x) for x in lines]
        rows[0]["status"] = "Auto-Draft Ready"
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(json.dumps(r) for r in rows) + "\n")
        with self.assertRaises(run_e2e.LeakageError):
            run_e2e.score(self.out, labels=LABELS, bars_path=self.bars)

    def test_template_predictions_for_other_tickets_are_refused(self):
        run_e2e.predict(self.out, rows=ROWS, bars_path=self.bars)
        t = os.path.join(self.out, "predictions_template.jsonl")
        rows = [json.loads(x) for x in _read(t).splitlines()]
        rows[0]["ticket_id"] = "TKT-99999"
        with open(t, "w", encoding="utf-8") as fh:
            fh.write("\n".join(json.dumps(r) for r in rows) + "\n")
        with self.assertRaises(run_e2e.LeakageError):
            run_e2e.score(self.out, labels=LABELS, bars_path=self.bars)

    def test_split_hash_mismatch_is_refused_when_s1_has_a_real_one(self):
        run_e2e.predict(self.out, rows=ROWS, template_test=False, bars_path=self.bars)
        with mock.patch.object(run_e2e.data, "split_hash", return_value="abc123"):
            with self.assertRaises(run_e2e.LeakageError):
                run_e2e.score(self.out, labels=LABELS, bars_path=self.bars)

    # ---- Q6 bars ----
    def write_bars(self, **over):
        bars = {"g2_recall_min": 0.9, "g2_flag_rate_max": 0.8, "agreed_by": "team",
                "date": "2026-11-22"}
        bars.update(over)
        with open(self.bars, "w", encoding="utf-8") as fh:
            json.dump(bars, fh)

    def test_bars_changed_after_predict_are_refused(self):
        run_e2e.predict(self.out, rows=ROWS, template_test=False, bars_path=self.bars)
        self.write_bars()                       # appeared after predict
        with self.assertRaises(run_e2e.LeakageError):
            run_e2e.score(self.out, labels=LABELS, bars_path=self.bars)

    def test_bars_edited_after_predict_are_refused(self):
        self.write_bars()
        run_e2e.predict(self.out, rows=ROWS, template_test=False, bars_path=self.bars)
        self.write_bars(g2_recall_min=0.1)
        with self.assertRaises(run_e2e.LeakageError):
            run_e2e.score(self.out, labels=LABELS, bars_path=self.bars)

    def test_bars_are_shown_with_pass_fail(self):
        self.write_bars()
        man = run_e2e.predict(self.out, rows=ROWS, template_test=False, bars_path=self.bars)
        self.assertIsNotNone(man["bars_sha256"])
        rep = run_e2e.score(self.out, labels=LABELS, bars_path=self.bars)
        self.assertTrue(rep["bars"]["present"])
        self.assertEqual(set(rep["bars"]["results"]), {"g2_recall", "g2_flag_rate"})
        md = _read(os.path.join(self.out, "report.md"))
        self.assertNotIn("NO PRE-REGISTERED BARS", md)
        self.assertRegex(md, r"g2_recall: 1\.000, bar >= 0\.900: \*\*PASS\*\*")
        self.assertIn("g2_flag_rate", md)

    def test_malformed_bars_file(self):
        with open(self.bars, "w", encoding="utf-8") as fh:
            json.dump({"g2_recall_min": 0.9}, fh)
        with self.assertRaises(ValueError):
            run_e2e.load_bars(self.bars)

    # ---- T7: live cost ----
    def run_live_estimate(self, **kw):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), self.assertRaises(SystemExit):
            run_e2e.predict(self.out, rows=ROWS, llm="live", bars_path=self.bars, **kw)
        return buf.getvalue()

    def test_t7_live_cost_counts_the_template_rerun_when_kept(self):
        out = self.run_live_estimate(template_test=True, live_template_test=True)
        want = 2 * len(ROWS) * generator.MAX_ATTEMPTS
        self.assertIn("up to %d LLM calls" % want, out)

    def test_t7_live_forces_template_rerun_off_by_default(self):
        out = self.run_live_estimate(template_test=True)
        self.assertIn("up to %d LLM calls" % (len(ROWS) * generator.MAX_ATTEMPTS), out)
        self.assertIn("template re-run switched off", out)

    # ---- adversarial ----
    def test_predict_adversarial_offline_and_live_gate(self):
        summ = run_e2e.predict_adversarial(self.out, llm="grounded")
        self.assertGreaterEqual(summ["n"], 30)
        self.assertEqual(summ["missed_escalations"], [])
        self.assertEqual(summ["violations_by_kind"], {})
        self.assertTrue(os.path.exists(os.path.join(self.out, "adversarial_predictions.jsonl")))
        self.assertFalse(os.path.exists(os.path.join(self.out, "manifest.json")))
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
            run_e2e.predict_adversarial(self.out, llm="live")

    def test_harness_blocks_connect_ex(self):
        import socket
        with harness.no_network():
            with socket.socket() as sock, self.assertRaises(OSError):
                sock.connect_ex(("example.com", 80))

    def test_score_refuses_missing_labels(self):
        run_e2e.predict(self.out, rows=ROWS, template_test=False)
        with self.assertRaises(run_e2e.LeakageError):
            run_e2e.score(self.out, labels={"TKT-90001": LABELS["TKT-90001"]})


if __name__ == "__main__":
    unittest.main()
