import json
import tempfile
import unittest
from pathlib import Path

from src.console import (display_subject, load_holdout_escalation_summary,
                         session_escalation_summary, threshold_preview, ticket_summary)
from src.interfaces import GR2, GR3, NO_SUBJECT, Thresholds
from src.pipeline import run


def setUpModule():
    from tests.pipeline_fixture import install_pipeline_fixture
    install_pipeline_fixture()


def tearDownModule():
    unittest.doModuleCleanups()


class TestConsole(unittest.TestCase):
    def test_empty_subject_is_displayed_as_placeholder(self):
        for subject in (None, "", "   ", "\t"):
            with self.subTest(subject=subject):
                self.assertEqual(display_subject(subject), NO_SUBJECT)

    def test_subject_is_trimmed_when_present(self):
        self.assertEqual(display_subject("  VPN outage  "), "VPN outage")

    def test_ticket_summary_exposes_skeleton_fields(self):
        result = run("  ", "I cannot log in to the portal")
        view = ticket_summary(result)
        self.assertEqual(view["subject"], NO_SUBJECT)
        self.assertIn(view["status"], ("Auto-Draft Ready", "Escalate"))
        self.assertIsInstance(view["reasons"], list)
        self.assertIsInstance(view["caveat"], str)
        self.assertEqual(set(view["confidence"]), {"type", "queue", "priority", "overall"})
        self.assertGreaterEqual(view["latency_ms"], 0)
        self.assertEqual(set(view["timings_ms"]), {
            "clean", "language", "classify", "retrieve", "gate", "draft", "validate", "finalize"})
        self.assertTrue(all(value >= 0 for value in view["timings_ms"].values()))
        self.assertIsInstance(view["precedents"], list)
        self.assertIsInstance(view["cited_ids"], list)
        if view["precedents"]:
            self.assertEqual(
                set(view["precedents"][0]), {"ticket_id", "similarity", "snippet"})

    def test_operator_overrides_only_change_display_labels(self):
        result = run("VPN", "The VPN has a total outage.")
        view = ticket_summary(result, {
            "type": "Request",
            "queue": "IT Support",
            "priority": "low",
        })
        self.assertEqual(view["type"], "Request")
        self.assertEqual(view["queue"], "IT Support")
        self.assertEqual(view["priority"], "low")
        self.assertEqual(view["status"], result.gate.status)
        self.assertEqual(view["overrides"], {
            "type": "Request", "queue": "IT Support", "priority": "low"})

    def test_threshold_preview_changes_badge_without_changing_metrics(self):
        result = run("Login", "I cannot log in to the customer portal")
        original_gate = result.gate
        original_metrics = session_escalation_summary([result])

        confidence_preview = threshold_preview(result, Thresholds(tau_confidence=1.0))
        similarity_preview = threshold_preview(result, Thresholds(tau_retrieval=1.0))

        self.assertIn(GR2, [reason.code for reason in confidence_preview.reasons])
        self.assertIn(GR3, [reason.code for reason in similarity_preview.reasons])
        self.assertNotEqual(confidence_preview.status, result.gate.status)
        self.assertNotEqual(similarity_preview.status, result.gate.status)
        self.assertIs(result.gate, original_gate)
        self.assertEqual(session_escalation_summary([result]), original_metrics)

    def test_session_escalation_share_and_groups(self):
        results = [
            run("VPN", "The VPN has a total outage."),
            run("Login", "I cannot log in to the portal."),
        ]
        summary = session_escalation_summary(results)
        self.assertEqual(summary["n_tickets"], 2)
        self.assertEqual(summary["n_escalated"],
                         sum(result.gate.status == "Escalate" for result in results))
        self.assertEqual(sum(row["count"] for row in summary["groups"]),
                         sum(len({reason.code for reason in result.gate.reasons})
                             for result in results if result.gate.status == "Escalate"))
        self.assertTrue(all({"reason", "queue", "count"} == set(row)
                            for row in summary["groups"]))

    def test_holdout_summary_reads_scored_report(self):
        report = {
            "n": 20,
            "escalation_share": {
                "predicted": {"share": 0.25, "by_rule": {"GR1": 0.2, "GR3": 0.05}},
                "true_gr1_share": 0.15,
            },
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.json"
            path.write_text(json.dumps(report), encoding="utf-8")
            self.assertEqual(load_holdout_escalation_summary(path), {
                "n_tickets": 20,
                "share": 0.25,
                "share_by_reason": {"GR1": 0.2, "GR3": 0.05},
                "true_gr1_share": 0.15,
            })

    def test_holdout_summary_is_unavailable_without_scored_report(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing.json"
            self.assertIsNone(load_holdout_escalation_summary(path))


if __name__ == "__main__":
    unittest.main()
