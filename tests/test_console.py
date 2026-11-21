import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

from src import classifier
from src.console import (cited_draft_markdown, display_subject, load_holdout_escalation_summary,
                         session_escalation_summary, session_outage_groups, threshold_preview,
                         ticket_summary)
from src.interfaces import (GR2, GR3, NO_SUBJECT, OUTCOME_OK, DraftResult, Thresholds)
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

    def test_cited_draft_links_only_cited_ids_and_escapes_html(self):
        markdown = cited_draft_markdown(
            "See [TKT-00001] and [TKT-00002]. <script>alert(1)</script>",
            ["TKT-00001"],
        )
        self.assertIn("[TKT-00001](#past-answer-TKT-00001)", markdown)
        self.assertIn("[TKT-00002]", markdown)
        self.assertNotIn("(#past-answer-TKT-00002)", markdown)
        self.assertIn("&lt;script&gt;", markdown)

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

    def test_ticket_summary_exposes_cleaned_full_answers_only_for_citations(self):
        result = run("Login", "I cannot log in to the portal")
        precedent = replace(
            result.retrieval.results[0],
            answer="Reset <name>.\nUse <tel_num>.",
        )
        retrieval = replace(
            result.retrieval,
            results=[precedent] + result.retrieval.results[1:],
        )
        draft = DraftResult(
            "Use the reset flow [%s]." % precedent.ticket_id, "en",
            [precedent.ticket_id], [], True, OUTCOME_OK, 1,
        )
        view = ticket_summary(replace(result, retrieval=retrieval, draft=draft))
        self.assertEqual(view["cited_answers"], {
            precedent.ticket_id: "Reset .\nUse .",
        })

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
        # Pin the stub triage: this test needs a ticket that starts as Auto-Draft Ready so the
        # preview can flip it. A real trained model on disk may already escalate it (GR1/GR2).
        with tempfile.TemporaryDirectory() as directory, \
                mock.patch.object(classifier, "MODEL_PATH", Path(directory) / "none.joblib"):
            result = run("Login", "I cannot log in to the customer portal")
        self.assertEqual(result.gate.status, "Auto-Draft Ready")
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

    def test_outage_groups_require_three_incidents_sharing_the_top_precedent(self):
        base = run("VPN", "The VPN service is down.")
        incident = replace(base.triage, type="Incident")
        tickets = [
            replace(base, triage=incident),
            replace(base, triage=incident),
            replace(base, triage=incident),
        ]
        groups = session_outage_groups(tickets)
        self.assertEqual(groups, [{
            "precedent_id": base.retrieval.results[0].ticket_id,
            "count": 3,
        }])
        self.assertEqual(session_outage_groups(tickets[:2]), [])

        unrelated = replace(base.retrieval.results[0], ticket_id="TKT-99999")
        split_group = tickets[:2] + [
            replace(tickets[2], retrieval=replace(
                base.retrieval, results=[unrelated] + base.retrieval.results[1:]))
        ]
        self.assertEqual(session_outage_groups(split_group), [])

        non_incidents = [replace(base, triage=replace(base.triage, type="Request"))
                         for _ in range(3)]
        self.assertEqual(session_outage_groups(non_incidents), [])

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
