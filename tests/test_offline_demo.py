import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from src import generator, judge, pipeline
from src.interfaces import (GR5, OUTCOME_MODEL_UNAVAILABLE, OUTCOME_VALIDATION_FAILED,
                            Reason, STATUS_AUTO, DraftResult)
from src.sentineldesk import split


class TestOfflineDemo(unittest.TestCase):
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
