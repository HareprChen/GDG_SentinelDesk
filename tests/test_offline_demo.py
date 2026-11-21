import os
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

from streamlit.testing.v1 import AppTest

from src import classifier, generator, judge, pipeline, retriever
from src.interfaces import (GR5, OUTCOME_MODEL_UNAVAILABLE, OUTCOME_OK,
                            OUTCOME_VALIDATION_FAILED, Reason, STATUS_AUTO, DraftResult)
from src.sentineldesk import split


class TestOfflineDemo(unittest.TestCase):
    def setUp(self):
        from tests.pipeline_fixture import install_pipeline_fixture
        # The fixture also pins development triage so these UI cases reach drafting.
        self.dependencies = install_pipeline_fixture(self.addCleanup)

    def test_offline_model_call_fails_fast_without_loading_credentials_or_client(self):
        with mock.patch.dict(os.environ, {"SENTINEL_OFFLINE": "1"}), \
                mock.patch.object(generator, "_load_dotenv") as load_dotenv:
            with self.assertRaisesRegex(generator.LLMUnavailable, "SENTINEL_OFFLINE"):
                generator.gemini_json("system", "user", {}, 0.0)
            self.assertFalse(judge.enabled())
        load_dotenv.assert_not_called()

    def test_offline_pipeline_keeps_triage_and_precedents_when_model_is_unavailable(self):
        with mock.patch.dict(os.environ, {"SENTINEL_OFFLINE": "1"}):
            result = pipeline.run("Login", "I cannot log in to the portal.")

        self.assertEqual(result.gate.status, STATUS_AUTO)
        self.assertIsNotNone(result.triage)
        self.assertIsNotNone(result.retrieval)
        self.assertTrue(result.retrieval.results)
        self.assertEqual(result.draft.outcome, OUTCOME_MODEL_UNAVAILABLE)
        self.assertIsNone(result.draft.draft)
        self.assertIn("model unavailable", result.draft_note)

    def test_offline_dataset_load_never_falls_back_to_download(self):
        with tempfile.TemporaryDirectory() as directory:
            missing_path = Path(directory) / "missing.csv"
            with mock.patch.dict(os.environ, {"SENTINEL_OFFLINE": "1"}):
                with self.assertRaisesRegex(FileNotFoundError, "will not download"):
                    split.load_raw(missing_path)

    def test_console_cold_starts_and_handles_ticket_without_artifacts_or_data(self):
        self.dependencies.close()  # exercise real missing-index behavior, not the fixture
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        with tempfile.TemporaryDirectory() as directory:
            missing_model = Path(directory) / "missing-model.joblib"
            missing_index = Path(directory) / "missing-index.npz"
            with mock.patch.dict(os.environ, {"SENTINEL_OFFLINE": "1",
                                             "SENTINEL_RAG_INDEX": str(missing_index)}), \
                    mock.patch.object(retriever, "E5Encoder",
                                      side_effect=AssertionError("must not load model")) as encoder, \
                    mock.patch.object(classifier, "MODEL_PATH", missing_model), \
                    mock.patch.object(
                        split, "load_raw",
                        side_effect=AssertionError("offline app must not load remote data")) as load_raw:
                app = AppTest.from_file(str(app_path)).run()
                self.assertFalse(app.exception)
                self.assertTrue(any("Offline mode is enabled" in item.value for item in app.info))
                self.assertTrue(any("Pre-trained triage artifact is unavailable"
                                    in item.value for item in app.warning))

                app.text_area[0].set_value("I cannot log in to the portal.")
                app.button[0].click()
                app.run()

                self.assertFalse(app.exception)
                self.assertTrue(any("Retrieved precedents" in item.value
                                    for item in app.subheader))
                self.assertTrue(any("No draft available" in item.value
                                    for item in app.info))
                self.assertTrue(any("Tickets will escalate" in item.value for item in app.warning))
                self.assertTrue(any("No precedents were retrieved" in item.value for item in app.info))
                result = app.session_state["latest_ticket_result"]
                self.assertEqual(result.gate.status, "Escalate")
                self.assertIn("GR7", [reason.code for reason in result.gate.reasons])
                self.assertIsNone(result.draft)
                encoder.assert_not_called()
                load_raw.assert_not_called()

    def test_retrieval_warning_respects_configured_index_path(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        with tempfile.TemporaryDirectory() as directory:
            custom = Path(directory) / "custom-index.npz"
            custom.touch()  # startup checks presence; serving is supplied by the test fixture
            with mock.patch.dict(os.environ, {"SENTINEL_RAG_INDEX": str(custom)}), \
                    mock.patch.object(retriever, "INDEX_PATH", Path(directory) / "absent.npz"):
                app = AppTest.from_file(str(app_path)).run()
                self.assertFalse(app.exception)
                self.assertFalse(any("Pre-built retrieval index is unavailable" in item.value
                                     for item in app.warning))

    def test_sidebar_thresholds_change_preview_badge_not_session_metrics(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        with tempfile.TemporaryDirectory() as directory:
            missing_model = Path(directory) / "missing-model.joblib"
            with mock.patch.dict(os.environ, {"SENTINEL_OFFLINE": "1"}), \
                    mock.patch.object(classifier, "MODEL_PATH", missing_model):
                app = AppTest.from_file(str(app_path)).run()
                app.text_area[0].set_value("I cannot log in to the customer portal.")
                app.button[0].click()
                app.run()
                self.assertTrue(any(item.label == "Tickets this session"
                                    and item.value == "1" for item in app.metric))
                self.assertTrue(any(item.label == "Escalated" and item.value == "0"
                                    for item in app.metric))

                confidence_slider = next(
                    item for item in app.slider if item.label == "Confidence threshold")
                confidence_slider.set_value(1.0)
                app.run()

                self.assertTrue(any("Escalate to On-Call Engineer" in item.value
                                    for item in app.error))
                self.assertTrue(any(item.label == "Escalated" and item.value == "0"
                                    for item in app.metric))
                self.assertTrue(any("preview" in item.value.lower()
                                    for item in app.caption))
                confidence_slider.set_value(0.45)
                similarity_slider = next(
                    item for item in app.slider if item.label == "Similarity threshold")
                similarity_slider.set_value(1.0)
                app.run()
                self.assertTrue(any("Escalate to On-Call Engineer" in item.value
                                    for item in app.error))
                self.assertTrue(any(item.label == "Escalated" and item.value == "0"
                                    for item in app.metric))

    def test_cited_draft_links_to_cleaned_historical_answer(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        with mock.patch.dict(os.environ, {"SENTINEL_OFFLINE": "1"}):
            result = pipeline.run("Login", "I cannot log in to the portal.")
        precedent = replace(
            result.retrieval.results[0],
            answer="Reset <name>.\nUse the password page.",
        )
        result = replace(
            result,
            retrieval=replace(
                result.retrieval,
                results=[precedent] + result.retrieval.results[1:],
            ),
        )
        draft = DraftResult(
            "Use the password reset flow [%s]." % precedent.ticket_id, "en",
            [precedent.ticket_id], [],
            True, OUTCOME_OK, 1,
        )
        result = replace(result, draft=draft)
        with mock.patch.object(pipeline, "run", return_value=result):
            app = AppTest.from_file(str(app_path)).run()
            app.text_area[0].set_value("I cannot log in to the portal.")
            app.button[0].click()
            app.run()

        self.assertFalse(app.exception)
        self.assertTrue(any(
            "[%s](#past-answer-%s)" % (precedent.ticket_id, precedent.ticket_id) in item.value
            for item in app.markdown
        ))
        self.assertTrue(any(
            item.value == "Reset .\nUse the password page."
            for item in app.text
        ))

    def test_console_shows_outage_banner_for_three_matching_incidents(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        with mock.patch.dict(os.environ, {"SENTINEL_OFFLINE": "1"}):
            base = pipeline.run("VPN", "The VPN service is down.")
        triage = replace(base.triage, type="Incident")
        results = [
            replace(base, triage=triage, ticket=replace(
                base.ticket, body="The VPN service is down. Ticket %d" % index))
            for index in range(3)
        ]
        with mock.patch.object(pipeline, "run", side_effect=results):
            app = AppTest.from_file(str(app_path)).run()
            for index in range(3):
                app.text_area[0].set_value("The VPN service is down. Ticket %d" % index)
                app.button[0].click()
                app.run()

        self.assertFalse(app.exception)
        self.assertTrue(any(
            "Potential Major Incident Outage" in item.value
            and "3 tickets" in item.value
            and "timestamps are unavailable" in item.value
            for item in app.warning
        ))

    def test_validation_failure_keeps_triage_and_retrieval_visible(self):
        failed = DraftResult(
            None, "en", [], [], False, OUTCOME_VALIDATION_FAILED, 2,
            [Reason(GR5, "Draft withheld: validation failed")],
        )
        with mock.patch.object(generator, "draft", return_value=failed):
            result = pipeline.run("Login", "I cannot log in to the portal.")

        self.assertEqual(result.gate.status, "Escalate")
        self.assertIsNotNone(result.triage)
        self.assertIsNotNone(result.retrieval)
        self.assertTrue(result.retrieval.results)
        self.assertIsNone(result.draft.draft)
        self.assertIn(GR5, [reason.code for reason in result.gate.reasons])
        self.assertIn("Draft withheld", result.draft_note)


if __name__ == "__main__":
    unittest.main()
