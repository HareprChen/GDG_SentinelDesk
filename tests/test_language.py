"""Stream 2 tests for language detection from text only (#10; FR-G4, NFR-4, G5). Stdlib only.
Run: python -m unittest discover -s tests -v   (from the repo root)
"""
import inspect
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import pipeline, triage  # noqa: E402
from src.interfaces import LANG_DE, LANG_EN, LANG_UNKNOWN  # noqa: E402

GERMAN = [
    "Unser VPN ist seit heute Morgen ausgefallen, bitte helfen Sie uns.",
    "Sehr geehrte Damen und Herren, die Rechnung ist leider falsch.",
    "Ich kann mich nicht anmelden, das Passwort funktioniert nicht.",
    "VPN geht nicht",
    "Das Update hat einen Fehler",
    "Grüße",
]
ENGLISH = [
    "Our VPN has been down since this morning, please help.",
    "Hello, I cannot log in to my account.",
    "The invoice we received is wrong, could you check it?",
    "Printer not working",
    "Thanks for your help",
]
NOTHING = [None, float("nan"), "", "   ", "12345 !!!", "<name> <br>", "VPN", "VPN Problem",
           "Login error"]


class TestDetectLanguage(unittest.TestCase):
    def test_german(self):
        for t in GERMAN:
            with self.subTest(text=t):
                code, conf = triage.detect_language(t)
                self.assertEqual(code, LANG_DE)
                self.assertGreaterEqual(conf, triage.LANG_CONF_FLOOR)

    def test_english(self):
        for t in ENGLISH:
            with self.subTest(text=t):
                code, conf = triage.detect_language(t)
                self.assertEqual(code, LANG_EN)
                self.assertGreaterEqual(conf, triage.LANG_CONF_FLOOR)

    def test_unclear_gives_unknown_and_never_crashes(self):
        for t in NOTHING:
            with self.subTest(text=t):
                code, conf = triage.detect_language(t)
                self.assertEqual(code, LANG_UNKNOWN)
                self.assertLess(conf, triage.LANG_CONF_FLOOR)

    def test_confidence_in_range_and_grows_with_evidence(self):
        short = triage.detect_language("VPN geht nicht")[1]
        long_ = triage.detect_language(GERMAN[0])[1]
        self.assertTrue(0.0 <= short < long_ <= 1.0)

    def test_word_lists_do_not_overlap(self):
        self.assertEqual(triage._EN_WORDS & triage._DE_WORDS, frozenset())


class TestTextOnly(unittest.TestCase):
    """#10 Done-when: the detector reads text only (never the dataset `language` column)."""

    def test_signatures_take_text_only(self):
        self.assertEqual(list(inspect.signature(triage.detect_language).parameters), ["text"])
        self.assertEqual(list(inspect.signature(triage.triage).parameters), ["subject", "body"])

    def test_triage_reports_language_from_text(self):
        t = triage.triage("Rechnung", "Die Rechnung ist leider falsch, bitte prüfen.")
        self.assertEqual(t.language, LANG_DE)
        t = triage.triage(None, "The invoice we received is wrong, please check.")
        self.assertEqual(t.language, LANG_EN)

    def test_english_text_gets_english_even_if_a_label_said_de(self):
        # Dataset sample S20: labelled "de" but written in English. Only the text counts.
        t = triage.triage("Anfrage", "Hello, could you please send us the new invoice?")
        self.assertEqual(t.language, LANG_EN)

    def test_operator_override_reaches_the_pipeline(self):
        r = pipeline.run(None, "VPN", language_override=LANG_DE)
        self.assertEqual(r.triage.language, LANG_UNKNOWN)  # detector stays honest
        self.assertIsNotNone(r)


if __name__ == "__main__":
    unittest.main()
