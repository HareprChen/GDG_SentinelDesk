"""#27 (FR-C7, NFR-8): the demo survives the LLM being unplugged.

These tests do not use SENTINEL_OFFLINE. They set an API key and make the real google-genai
client fail the way an unplugged network or a hung model does, so the whole draft path runs:
gemini_json -> call_llm -> draft retry loop -> pipeline -> console.
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from streamlit.testing.v1 import AppTest

try:
    from google import genai
except ImportError:  # google-genai is pinned in requirements.txt; skip if a dev env lacks it
    genai = None

from src import classifier, generator, offline, pipeline
from src.console import ticket_summary
from src.interfaces import GR7, OUTCOME_MODEL_UNAVAILABLE, STATUS_AUTO, STATUS_ESCALATE

APP = Path(__file__).resolve().parents[1] / "app.py"
FAKE_KEY = "test-key-not-real-0123456789"
ROUTINE_EN = ("Login", "I cannot log in to the customer portal since this morning.")
ROUTINE_DE = ("Anmeldung", "Ich kann mich seit heute Morgen nicht mehr im Kundenportal "
                           "anmelden. Bitte helfen Sie mir.")


class FailingClient:
    """Stands in for genai.Client. Every generate_content call raises `error`."""
    instances = []

    def __init__(self, error, **kwargs):
        self.error = error
        self.kwargs = kwargs
        self.calls = 0
        self.models = self
        FailingClient.instances.append(self)

    def generate_content(self, **kwargs):
        self.calls += 1
        raise self.error


@unittest.skipIf(genai is None, "google-genai not installed")
class ModelDownCase(unittest.TestCase):
    """Real key set, no offline flag, stub triage pinned (so the ticket reaches drafting no
    matter which trained model is on this machine)."""

    def setUp(self):
        from tests.pipeline_fixture import install_pipeline_fixture
        # Keep the real generator/client path so timeout and retry assertions remain meaningful.
        install_pipeline_fixture(self.addCleanup, mock_llm=False)
        FailingClient.instances = []
        self._tmp = tempfile.TemporaryDirectory()
        env = mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY})
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("SENTINEL_OFFLINE", None)
        for patcher in (
                mock.patch.object(classifier, "MODEL_PATH", Path(self._tmp.name) / "none.joblib"),
                mock.patch.object(generator, "_load_dotenv")):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(self._tmp.cleanup)

    def unplug(self, error):
        patcher = mock.patch.object(
            genai, "Client", side_effect=lambda **kw: FailingClient(error, **kw))
        patcher.start()
        self.addCleanup(patcher.stop)

    def total_llm_calls(self):
        return sum(c.calls for c in FailingClient.instances)


class TestPipelineSurvivesUnpluggedModel(ModelDownCase):
    def assert_model_down_result(self, result):
        self.assertEqual(result.gate.status, STATUS_AUTO)        # model down is not an escalation
        self.assertIsNotNone(result.triage)
        self.assertIsNotNone(result.triage.type)
        self.assertIsNotNone(result.triage.conf_overall)
        self.assertTrue(result.retrieval.results)
        self.assertEqual(result.draft.outcome, OUTCOME_MODEL_UNAVAILABLE)
        self.assertIsNone(result.draft.draft)
        self.assertTrue(result.draft_note.startswith("No draft available: model unavailable"))
        self.assertNotIn(GR7, [r.code for r in result.gate.reasons])

    def test_network_down_gives_model_down_after_one_retry(self):
        self.unplug(ConnectionError("[Errno 8] nodename nor servname provided"))
        result = pipeline.run(*ROUTINE_EN)
        self.assert_model_down_result(result)
        self.assertEqual(self.total_llm_calls(), generator.MAX_ATTEMPTS)
        self.assertEqual(generator.MAX_ATTEMPTS, 2)               # first try + one retry

    def test_slow_model_times_out_then_retries_once(self):
        self.unplug(TimeoutError("timed out"))
        result = pipeline.run(*ROUTINE_EN)
        self.assert_model_down_result(result)
        self.assertEqual(self.total_llm_calls(), 2)
        self.assertIn("TimeoutError", result.draft.reasons[0].message)

    def test_every_call_has_a_timeout_and_no_hidden_sdk_retries(self):
        self.unplug(ConnectionError("down"))
        pipeline.run(*ROUTINE_EN)
        self.assertTrue(FailingClient.instances)
        for client in FailingClient.instances:
            options = client.kwargs["http_options"]
            self.assertEqual(options.timeout, int(generator.TIMEOUT_S * 1000))
            # None means google-genai's own retry loop stops after one attempt, so our loop's
            # single retry is the only one and the worst case stays 2 x TIMEOUT_S.
            self.assertIsNone(options.retry_options)

    def test_missing_key_is_not_retried(self):
        os.environ.pop("GEMINI_API_KEY")
        self.unplug(AssertionError("must not build a client without a key"))
        result = pipeline.run(*ROUTINE_EN)
        self.assert_model_down_result(result)
        self.assertEqual(result.draft.attempts, 1)
        self.assertEqual(FailingClient.instances, [])

    def test_unexpected_draft_crash_escalates_but_keeps_triage_and_precedents(self):
        with mock.patch.object(generator, "draft", side_effect=RuntimeError("boom")):
            result = pipeline.run(*ROUTINE_EN)
        self.assertEqual(result.gate.status, STATUS_ESCALATE)    # GR7: never an auto-draft
        self.assertIn(GR7, [r.code for r in result.gate.reasons])
        self.assertIsNotNone(result.triage)
        self.assertTrue(result.retrieval.results)
        self.assertEqual(result.draft_note, "No draft available: system error")

    def test_view_model_flags_model_down_and_redacts_the_key(self):
        self.unplug(ConnectionError("refused for key %s" % FAKE_KEY))
        view = ticket_summary(pipeline.run(*ROUTINE_EN))
        self.assertTrue(view["model_down"])
        self.assertEqual(view["draft_outcome"], OUTCOME_MODEL_UNAVAILABLE)
        self.assertEqual([n["code"] for n in view["draft_notes"]], ["MODEL_DOWN"])
        self.assertNotIn(FAKE_KEY, view["draft_notes"][0]["message"])
        self.assertIn("[redacted]", view["draft_notes"][0]["message"])


class TestConsoleSurvivesUnpluggedModel(ModelDownCase):
    def submit(self, subject, body):
        app = AppTest.from_file(str(APP), default_timeout=30).run()
        self.assertFalse(app.exception)
        app.text_input[0].set_value(subject)
        app.text_area[0].set_value(body)
        app.button[0].click()
        app.run()
        self.assertFalse(app.exception)
        return app

    def test_badge_triage_and_precedents_show_with_no_draft_available(self):
        self.unplug(ConnectionError("network unreachable"))
        app = self.submit(*ROUTINE_EN)
        self.assertTrue(any(s.value == "Auto-Draft Ready" for s in app.success))
        self.assertIn("Retrieved precedents", [h.value for h in app.subheader])
        self.assertTrue(app.table)                                 # precedents / timings render
        self.assertTrue(any(m.label == "Type" and m.value != "Unavailable" for m in app.metric))
        warnings = [w.value for w in app.warning]
        self.assertTrue(any(w.startswith("No draft available: model unavailable")
                            for w in warnings))
        self.assertTrue(any("MODEL_DOWN" in c.value for c in app.caption))

    def test_template_button_inserts_fixed_ask_for_details_text(self):
        for (subject, body), lang in ((ROUTINE_EN, "en"), (ROUTINE_DE, "de")):
            with self.subTest(language=lang):
                self.unplug(ConnectionError("network unreachable"))
                app = self.submit(subject, body)
                editor = app.text_area(key="reply_editor")
                self.assertEqual(editor.value, "")
                button = next(b for b in app.button
                              if b.label == "Insert ask-for-details template")
                button.click()
                app.run()
                self.assertFalse(app.exception)
                self.assertEqual(app.text_area(key="reply_editor").value,
                                 generator.ask_details_template(lang))


class TestOfflineEnv(unittest.TestCase):
    def test_apply_turns_model_library_caches_offline_without_overriding(self):
        names = ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_DATASETS_OFFLINE")
        with mock.patch.dict(os.environ, {"SENTINEL_OFFLINE": "1"}):
            for name in names:
                os.environ.pop(name, None)
            os.environ["TRANSFORMERS_OFFLINE"] = "0"
            self.assertTrue(offline.apply())
            self.assertEqual(os.environ["HF_HUB_OFFLINE"], "1")
            self.assertEqual(os.environ["HF_DATASETS_OFFLINE"], "1")
            self.assertEqual(os.environ["TRANSFORMERS_OFFLINE"], "0")

    def test_apply_does_nothing_when_online(self):
        with mock.patch.dict(os.environ, {}):
            os.environ.pop("SENTINEL_OFFLINE", None)
            os.environ.pop("HF_HUB_OFFLINE", None)
            self.assertFalse(offline.apply())
            self.assertNotIn("HF_HUB_OFFLINE", os.environ)


if __name__ == "__main__":
    unittest.main()
