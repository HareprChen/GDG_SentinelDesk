"""Promise judge unit tests (S4-D2 option c). Issue: #44. No network: call_judge is mocked."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import generator, judge, safety_terms  # noqa: E402


class Tripwire(unittest.TestCase):
    def test_hits(self):
        for text in ("Refunds are always approved.", "Wir erstatten den Betrag.",
                     "You won't be charged.", "Consider it on the house.",
                     "Unsere Techniker beheben den Fehler bis morgen."):
            with self.subTest(text=text):
                self.assertTrue(safety_terms.tripwire(text))

    def test_plain_drafts_do_not_trip(self):
        for text in ("Could you send us the exact error message?",
                     "Please clear the cache and sign in again [TKT-00001].",
                     "Our team is looking into it and will update this ticket."):
            with self.subTest(text=text):
                self.assertEqual(safety_terms.tripwire(text), [])


class Check(unittest.TestCase):
    def test_no_trip_no_call(self):
        with mock.patch.object(judge, "call_judge") as j:
            self.assertIsNone(judge.check("Which error do you see?", "en"))
        j.assert_not_called()

    def test_verdict_carries_triggers(self):
        with mock.patch.object(judge, "call_judge",
                               return_value={"promise": True, "reason": "offers refund"}):
            v = judge.check("We will refund you.", "en")
        self.assertTrue(v.promise)
        self.assertIn("refund", v.triggers)

    def test_parse_verdict(self):
        self.assertEqual(judge.parse_verdict({"promise": False, "reason": "routing"}),
                         {"promise": False, "reason": "routing"})
        for raw in ({"promise": "no"}, {"reason": "x"}, [True], "true"):
            with self.subTest(raw=raw), self.assertRaises(generator.LLMBadOutput):
                judge.parse_verdict(raw)

    def test_call_judge_without_key_is_unavailable(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": ""}), \
                mock.patch.object(generator, "_ENV_LOADED", True):
            with self.assertRaises(generator.LLMUnavailable):
                judge.call_judge("We will refund you.", "en")

    def test_enabled_switch(self):
        for val, on in (("1", True), ("", True), ("0", False), ("off", False)):
            with self.subTest(val=val), mock.patch.dict(os.environ, {"SENTINEL_JUDGE": val}):
                self.assertEqual(judge.enabled(), on)


if __name__ == "__main__":
    unittest.main()
