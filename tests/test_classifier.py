"""Stream 2 tests for the triage classifier (#8) on a SMALL MADE-UP dataset. No real tickets are
read here, so these tests can never leak the holdout. Skipped when scikit-learn is missing.
Run: python -m unittest discover -s tests -v   (from the repo root)
"""
import itertools
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import triage  # noqa: E402
from src.interfaces import TriageResult  # noqa: E402

try:
    import sklearn  # noqa: F401
    HAS_SK = True
except ImportError:
    HAS_SK = False

INCIDENTS_EN = ["Total VPN outage, nobody can connect", "Server down since this morning",
                "Email system is down for the whole office", "Database outage, orders failing",
                "Network down in the hospital, urgent", "Login service down for all users"]
INCIDENTS_DE = ["VPN Ausfall, niemand kann sich verbinden", "Server seit heute Morgen ausgefallen",
                "E-Mail System im ganzen Büro ausgefallen", "Datenbank Ausfall, Bestellungen scheitern"]
REQUESTS_EN = ["Please send me a copy of last month's invoice", "Could you update our billing address",
               "Please change the payment method on our account", "I need a refund for a double charge",
               "Can you resend the invoice for order 12", "Please add VAT number to the invoice"]
REQUESTS_DE = ["Bitte senden Sie mir die Rechnung vom letzten Monat",
               "Können Sie unsere Rechnungsadresse ändern", "Bitte die Zahlungsart im Konto ändern",
               "Bitte Rechnung für Bestellung 12 erneut senden"]


def fake_rows():
    """About 80 rows with an obvious pattern: outages are high-priority Incidents in Technical
    Support; billing asks are low/medium Requests in Billing and Payments."""
    rows = []
    for i, (t, subj) in enumerate(itertools.product(INCIDENTS_EN + INCIDENTS_DE,
                                                    (None, "Urgent", "", "Outage"))):
        rows.append({"subject": subj, "body": t, "type": "Incident",
                     "queue": "Technical Support", "priority": "high"})
    for i, (t, subj) in enumerate(itertools.product(REQUESTS_EN + REQUESTS_DE,
                                                    (None, "Invoice", "", "Billing"))):
        rows.append({"subject": subj, "body": t, "type": "Request",
                     "queue": "Billing and Payments", "priority": "low" if i % 2 else "medium"})
    return rows


@unittest.skipUnless(HAS_SK, "scikit-learn not installed")
class TestClassifier(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from src import classifier
        cls.clf = classifier
        cls.model = classifier.train(fake_rows(), split_hash="fake-test-split")

    def test_predicts_all_three_heads_with_probabilities(self):
        r = self.model.predict("VPN", "Total VPN outage at the hospital, nobody can connect")
        self.assertIsInstance(r, TriageResult)
        self.assertEqual((r.type, r.queue, r.priority), ("Incident", "Technical Support", "high"))
        for v in (r.conf_type, r.conf_queue, r.conf_priority, r.conf_overall, r.p_high,
                  r.p_incident, r.language_conf):
            self.assertTrue(0.0 <= v <= 1.0)
        self.assertEqual(r.conf_overall, min(r.conf_type, r.conf_queue, r.conf_priority))
        self.assertEqual(r.language, "en")

    def test_learns_the_pattern_both_languages(self):
        hot = self.model.predict(None, "Unser VPN ist komplett ausgefallen, niemand kann arbeiten")
        cold = self.model.predict(None, "Please send me the invoice for last month")
        self.assertGreater(hot.p_high, cold.p_high)
        self.assertGreater(hot.p_incident, cold.p_incident)
        self.assertEqual(cold.queue, "Billing and Payments")
        self.assertEqual(hot.language, "de")

    def test_odd_subjects_and_bodies_never_crash(self):
        for s, b in itertools.product((None, "", "   ", float("nan")), (None, "", "help")):
            with self.subTest(subject=s, body=b):
                self.assertIsInstance(self.model.predict(s, b), TriageResult)

    def test_batch_probabilities_sum_to_one(self):
        out = self.model.predict_proba(["server down", "send invoice"])
        for head in ("type", "queue", "priority"):
            for probs in out[head]:
                self.assertAlmostEqual(sum(probs.values()), 1.0, places=5)

    def test_meta_records_split_and_calibration(self):
        m = self.model.meta
        self.assertEqual(m["split_hash"], "fake-test-split")
        self.assertEqual(m["n_rows"], len(fake_rows()))
        self.assertTrue(all(f >= 2 for f in m["calibrated_folds"].values()))

    def test_tiny_class_skips_calibration_instead_of_crashing(self):
        rows = fake_rows()[:3] + fake_rows()[-3:]
        rows[0] = dict(rows[0], queue="IT Support")   # a class with one example
        m = self.clf.train(rows)
        self.assertEqual(m.meta["calibrated_folds"]["queue"], 0)

    def test_missing_label_is_refused(self):
        rows = fake_rows()
        rows[5] = dict(rows[5], priority=None)
        with self.assertRaises(ValueError):
            self.clf.train(rows)

    def test_save_load_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            p = self.clf.save(self.model, Path(d) / "m.joblib")
            again = self.clf.load(p)
            a = self.model.predict(None, "server down since this morning")
            b = again.predict(None, "server down since this morning")
            self.assertEqual(a, b)


@unittest.skipUnless(HAS_SK, "scikit-learn not installed")
class TestTriageUsesModel(unittest.TestCase):
    """triage() switches to the trained model when the file exists; a broken file escalates."""

    def setUp(self):
        from src import classifier
        self.clf = classifier
        self.orig = classifier.MODEL_PATH
        self.tmp = tempfile.TemporaryDirectory()
        classifier.MODEL_PATH = Path(self.tmp.name) / "triage_model.joblib"
        triage._MODEL = triage._MODEL_FROM = None

    def tearDown(self):
        self.clf.MODEL_PATH = self.orig
        triage._MODEL = triage._MODEL_FROM = None
        self.tmp.cleanup()

    def test_no_model_file_uses_stub(self):
        r = triage.triage(None, "Please send the invoice")
        self.assertEqual(r.conf_overall, 0.70)   # the stub's fixed fake value

    def test_model_file_is_used(self):
        model = self.clf.train(fake_rows())
        self.clf.save(model, self.clf.MODEL_PATH)
        r = triage.triage(None, "Please send me a copy of last month's invoice")
        self.assertEqual(r, model.predict(None, "Please send me a copy of last month's invoice"))
        self.assertEqual(r.queue, "Billing and Payments")

    def test_broken_model_file_raises_so_pipeline_escalates(self):
        self.clf.MODEL_PATH.write_bytes(b"not a model")
        with self.assertRaises(Exception):
            triage.triage(None, "help")
        from src import pipeline
        r = pipeline.run(None, "Please send me the invoice for last month")
        self.assertEqual(r.gate.status, "Escalate")
        self.assertEqual(r.gate.reasons[-1].code, "GR7")


if __name__ == "__main__":
    unittest.main()
