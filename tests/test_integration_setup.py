"""Cross-stream preparation and console handoffs; no dataset, weights or API needed."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from scripts import train
from src import classifier, console, demo_bundle, pipeline, retriever
from src.sentineldesk import split


class PreparationTests(unittest.TestCase):
    def test_pending_retrieval_stops_before_data_or_training(self):
        with mock.patch.object(retriever, "build", None, create=True), \
                mock.patch.object(train.data, "load_split") as load:
            with self.assertRaisesRegex(RuntimeError, "PR #69"):
                train.prepare()
        load.assert_not_called()

    def test_only_training_rows_reach_classifier_and_split_hash_is_recorded(self):
        rows = [{"ticket_id": "TKT-00001", "body": "training only"}]
        holdout = [{"ticket_id": "TKT-00009", "body": "never train on this"}]
        with mock.patch.object(train.data, "load_split", return_value=(rows, holdout)), \
                mock.patch.object(train.data, "split_hash", return_value="frozen"), \
                mock.patch.object(classifier, "train") as fit, \
                mock.patch.object(classifier, "save", return_value=Path("model.joblib")), \
                mock.patch.object(retriever, "build", create=True) as build, \
                mock.patch.object(train.data, "load_holdout_labels") as labels:
            result = train.prepare()
            fit.assert_called_once_with(rows, split_hash="frozen")
            build.assert_called_once_with()
            labels.assert_not_called()
            self.assertTrue(result["retrieval_built"])

    def test_partial_preparation_never_builds_retrieval(self):
        with mock.patch.object(train.data, "load_split", return_value=([{}], [])), \
                mock.patch.object(train.data, "split_hash", return_value="frozen"), \
                mock.patch.object(classifier, "train"), \
                mock.patch.object(classifier, "save", return_value=Path("model.joblib")), \
                mock.patch.object(retriever, "build", create=True) as build:
            self.assertFalse(train.prepare(triage_only=True)["retrieval_built"])
            build.assert_not_called()

    def test_stale_split_stops_training(self):
        with mock.patch.object(train.data, "load_split", side_effect=ValueError("stale split")), \
                mock.patch.object(classifier, "train") as fit, \
                mock.patch.object(retriever, "build", create=True):
            with self.assertRaisesRegex(ValueError, "stale split"):
                train.prepare()
            fit.assert_not_called()


class ReadinessTests(unittest.TestCase):
    def test_stub_retrieval_is_required_failure(self):
        with tempfile.TemporaryDirectory() as directory, \
                mock.patch.object(split, "RAW_PATH", Path(directory) / "raw.csv"), \
                mock.patch.object(split, "PROCESSED_DIR", Path(directory)), \
                mock.patch.object(retriever, "INDEX_PATH", None, create=True):
            check = next(c for c in demo_bundle.file_checks() if c.name == "retrieval index")
            self.assertFalse(check.ok)
            self.assertTrue(check.required)

    def test_corrupt_manifest_is_reported_instead_of_crashing(self):
        with tempfile.TemporaryDirectory() as directory, \
                mock.patch.object(split, "RAW_PATH", Path(directory) / "raw.csv"), \
                mock.patch.object(split, "PROCESSED_DIR", Path(directory)):
            (Path(directory) / "split_manifest.json").write_text("{partial")
            check = next(c for c in demo_bundle.file_checks() if c.name == "split manifest")
            self.assertFalse(check.ok)

    def test_stub_or_malformed_report_never_becomes_product_metrics(self):
        base = {"n": 10, "escalation_share": {
            "predicted": {"share": .5, "by_rule": {}}, "true_gr1_share": .2}}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.json"
            for report in (dict(base, stub_run=True),
                           dict(base, manifest={"stub_streams": ["S3"]}),
                           dict(base, n="ten"),
                           dict(base, escalation_share={
                               "predicted": {"share": float("nan"), "by_rule": {}},
                               "true_gr1_share": .2}), {}, []):
                path.write_text(json.dumps(report))
                self.assertIsNone(console.load_holdout_escalation_summary(path))
            path.write_text("{partial")
            self.assertIsNone(console.load_holdout_escalation_summary(path))


class LanguageHandoffTests(unittest.TestCase):
    def test_console_passes_operator_language_and_labels_draft(self):
        from streamlit.testing.v1 import AppTest
        from src import triage
        with mock.patch.object(triage, "triage", side_effect=RuntimeError("fixture")):
            result = pipeline.run(None, "I need help with the customer portal.")
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        with mock.patch.object(pipeline, "run", return_value=result) as run:
            app = AppTest.from_file(str(app_path)).run()
            app.text_area[0].set_value("I need help with the customer portal.")
            next(s for s in app.selectbox if s.label == "Reply language").select("German")
            app.button[0].click().run()
            self.assertFalse(app.exception)
            run.assert_called_once_with(None, "I need help with the customer portal.",
                                        language_override="de")
            self.assertTrue(any("Draft, not sent" in c.value for c in app.caption))


if __name__ == "__main__":
    unittest.main()
