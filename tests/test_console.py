import unittest

from src.console import display_subject, ticket_summary
from src.interfaces import NO_SUBJECT
from src.pipeline import run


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


if __name__ == "__main__":
    unittest.main()
