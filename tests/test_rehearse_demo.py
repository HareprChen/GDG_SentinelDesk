"""Issue #28: the demo rehearsal script and its ticket file."""
import os
import tempfile
import unittest

from eval import harness, rehearse_demo
from src import pipeline
from src.interfaces import STATUS_AUTO, STATUS_ESCALATE


def setUpModule():
    from tests.pipeline_fixture import install_pipeline_fixture
    install_pipeline_fixture()


def tearDownModule():
    unittest.doModuleCleanups()


class TestDemoTickets(unittest.TestCase):
    def test_ticket_file_covers_the_demo_steps(self):
        tickets = rehearse_demo.load_tickets()
        steps = {t["step"] for t in tickets}
        self.assertTrue({"DM2", "DM3", "DM4"} <= steps)
        for t in tickets:
            self.assertIn(t["expect"]["status"], (STATUS_AUTO, STATUS_ESCALATE))
            self.assertTrue(t["body"].strip())
        by_id = {t["id"]: t for t in tickets}
        self.assertEqual(by_id["DM2"]["lang"], "de")            # NFR-13: German VPN outage
        self.assertIn("GR1", by_id["DM2"]["expect"]["reasons"])
        self.assertIn("GR4", by_id["DM4a"]["expect"]["reasons"])  # 100% SLA refund
        self.assertLessEqual(sum(t["seconds"] for t in tickets) + 90, rehearse_demo.DEMO_BUDGET_S)


class TestCheck(unittest.TestCase):
    def setUp(self):
        with harness.llm_mode("offline"):
            self.result = pipeline.run("", "help!!")

    def test_matching_expectation_has_no_problems(self):
        t = {"expect": {"status": self.result.gate.status,
                        "reasons": [r.code for r in self.result.gate.reasons]}}
        self.assertEqual(rehearse_demo.check(t, self.result, "offline"), [])

    def test_wrong_status_and_missing_reason_are_reported(self):
        other = STATUS_AUTO if self.result.gate.status == STATUS_ESCALATE else STATUS_ESCALATE
        problems = rehearse_demo.check({"expect": {"status": other, "reasons": ["GR99"]}},
                                       self.result, "offline")
        self.assertTrue(any("status" in p for p in problems))
        self.assertTrue(any("GR99" in p for p in problems))

    def test_draft_only_required_when_the_mode_can_draft(self):
        t = {"expect": {"draft_shown": True}}
        self.assertFalse(any("no draft" in p for p in rehearse_demo.check(t, self.result, "offline")))
        self.assertTrue(any("no draft" in p for p in rehearse_demo.check(t, self.result, "grounded")))


class TestMain(unittest.TestCase):
    def test_main_writes_a_report_and_never_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "rehearsal.md")
            code = rehearse_demo.main(["--llm", "offline", "--passes", "1", "--out", out])
            self.assertIn(code, (0, 1))   # 1 is expected while the triage model is untrained
            with open(out, encoding="utf-8") as fh:
                text = fh.read()
            self.assertIn("Demo rehearsal", text)
            self.assertIn("| 1 | DM2 |", text)


if __name__ == "__main__":
    unittest.main()
