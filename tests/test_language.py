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


HAS_LINGUA = triage._LINGUA is not None


def _wordlist(text):
    """Run the fallback detector alone (what users get without lingua installed)."""
    from src.data import clean
    cleaned = clean(text)
    if not triage._WORD_RE.search(cleaned.lower()):
        return LANG_UNKNOWN, 0.0
    return triage._detect_wordlist(cleaned)


class _Shared:
    """The same expectations hold for whichever detector runs."""
    detect = None

    def test_german(self):
        for t in GERMAN:
            with self.subTest(text=t):
                code, conf = self.detect(t)
                self.assertEqual(code, LANG_DE)
                self.assertTrue(0.0 < conf <= 1.0)

    def test_english(self):
        for t in ENGLISH:
            with self.subTest(text=t):
                code, conf = self.detect(t)
                self.assertEqual(code, LANG_EN)
                self.assertTrue(0.0 < conf <= 1.0)

    def test_unclear_gives_unknown_and_never_crashes(self):
        for t in NOTHING:
            with self.subTest(text=t):
                code, conf = self.detect(t)
                self.assertEqual(code, LANG_UNKNOWN)
                self.assertTrue(0.0 <= conf < 1.0)

    def test_confidence_grows_with_evidence(self):
        short = self.detect("VPN geht nicht")[1]
        long_ = self.detect(GERMAN[0])[1]
        self.assertTrue(0.0 <= short <= long_ <= 1.0)


class TestDetectLanguage(_Shared, unittest.TestCase):
    """The live detector (lingua if installed, else the word list)."""
    detect = staticmethod(triage.detect_language)

    def test_backend_reported(self):
        self.assertEqual(triage.LANG_BACKEND, "lingua" if HAS_LINGUA else "wordlist")


class TestWordListFallback(_Shared, unittest.TestCase):
    """The fallback must work on its own, so the demo survives a missing package."""
    detect = staticmethod(_wordlist)

    def test_word_lists_do_not_overlap(self):
        self.assertEqual(triage._EN_WORDS & triage._DE_WORDS, frozenset())


@unittest.skipUnless(HAS_LINGUA, "lingua-language-detector not installed")
class TestLingua(unittest.TestCase):
    def test_single_words_the_word_list_cannot_do(self):
        for t, want in (("Rechnung", LANG_DE), ("Drucker kaputt", LANG_DE),
                        ("Invoice", LANG_EN), ("Passwort zurücksetzen", LANG_DE)):
            with self.subTest(text=t):
                self.assertEqual(triage.detect_language(t)[0], want)
        self.assertEqual(_wordlist("Invoice")[0], LANG_UNKNOWN)  # why lingua is the primary

    def test_ambiguous_stays_unknown(self):
        for t in ("VPN Problem", "Login error", "Reset password", "VPN"):
            with self.subTest(text=t):
                code, conf = triage.detect_language(t)
                self.assertEqual(code, LANG_UNKNOWN)
                self.assertLess(conf, triage.LINGUA_CONF_FLOOR)

    def test_other_languages_are_unknown_not_forced_into_english(self):
        # kb_train holds Portuguese, Spanish and French tickets; judges may paste more.
        for t in ("Bonjour, mon imprimante ne marche plus depuis ce matin.",
                  "Prezado Serviço ao Cliente, escrevo para solicitar atenção imediata aos problemas.",
                  "Buenas tardes, necesito asistencia para configurar el cifrado de la base de datos."):
            with self.subTest(text=t):
                self.assertEqual(triage.detect_language(t)[0], LANG_UNKNOWN)

    def test_english_with_german_product_names_is_not_called_german(self):
        # kb_train TKT-00645 style: English sentence, German compound product name.
        t = ("Is it possible to get details on integrating Smart-Gartenbewässerung with Slack "
             "and Elasticsearch? Thank you!")
        self.assertNotEqual(triage.detect_language(t)[0], LANG_DE)

    def test_german_with_english_tech_words_stays_german(self):
        t = "Probleme mit dem Smart-Türklingel: die Verbindung bricht während der Spitzenzeiten ab."
        self.assertEqual(triage.detect_language(t)[0], LANG_DE)

    def test_runtime_error_falls_back_to_word_list(self):
        class Broken:
            def compute_language_confidence_values(self, text):
                raise RuntimeError("model failed")
        orig = triage._LINGUA
        try:
            triage._LINGUA = Broken()
            self.assertEqual(triage.detect_language(GERMAN[0])[0], LANG_DE)
        finally:
            triage._LINGUA = orig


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


class TestDraftLanguage(unittest.TestCase):
    """#10 box 2: the shown draft is in the detected language ("unknown" -> English), and the
    operator's override wins. Uses the eval harness's scripted model (no network) and the
    classifier STUB, so the result does not depend on a locally trained model."""

    @classmethod
    def setUpClass(cls):
        from src import classifier
        from eval import harness
        cls.harness = harness
        cls._orig = classifier.MODEL_PATH
        classifier.MODEL_PATH = classifier.REPO / "artifacts" / "__language_tests_use_the_stub__"
        triage._MODEL = triage._MODEL_FROM = None

    @classmethod
    def tearDownClass(cls):
        from src import classifier
        classifier.MODEL_PATH = cls._orig
        triage._MODEL = triage._MODEL_FROM = None

    def _draft(self, body, **kw):
        r = self.harness.run_ticket(None, body, mode="grounded", **kw)
        self.assertIsNotNone(r.draft, "expected a shown draft for %r" % body)
        self.assertTrue(r.draft.draft)
        return r

    def test_english_ticket_gets_english_draft(self):
        r = self._draft("The invoice we received is wrong, could you please check it for us?")
        self.assertEqual((r.triage.language, r.draft.language), (LANG_EN, LANG_EN))

    def test_german_ticket_gets_german_draft(self):
        r = self._draft("Die Rechnung ist leider falsch, bitte prüfen Sie das für uns.")
        self.assertEqual((r.triage.language, r.draft.language), (LANG_DE, LANG_DE))

    def test_unknown_language_gets_english_draft(self):
        r = self._draft("Bonjour, ma facture est incorrecte, pouvez-vous vérifier s'il vous plaît?")
        self.assertEqual((r.triage.language, r.draft.language), (LANG_UNKNOWN, LANG_EN))

    def test_operator_override_wins(self):
        r = self._draft("The invoice we received is wrong, could you please check it for us?",
                        language_override=LANG_DE)
        self.assertEqual((r.triage.language, r.draft.language), (LANG_EN, LANG_DE))
