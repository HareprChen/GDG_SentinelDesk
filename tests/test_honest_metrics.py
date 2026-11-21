import unittest
from pathlib import Path

from src import data, pipeline
from src.interfaces import CAVEAT


ROOT = Path(__file__).resolve().parents[1]


def setUpModule():
    from tests.pipeline_fixture import install_pipeline_fixture
    install_pipeline_fixture()


def tearDownModule():
    unittest.doModuleCleanups()


class TestHonestMetrics(unittest.TestCase):
    def test_fixed_caveat_is_present_in_readme(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(CAVEAT, readme)

    def test_escalation_share_has_total_and_per_rule_shares(self):
        results = [
            pipeline.run("VPN", "Total outage of our VPN, hospital offline."),
            pipeline.run("Login", "I cannot log in to the portal."),
        ]
        share = data.escalation_share(results, scope="session")

        self.assertEqual(share.n_tickets, 2)
        self.assertGreaterEqual(share.n_escalated, 0)
        self.assertGreaterEqual(share.share, 0.0)
        self.assertLessEqual(share.share, 1.0)
        self.assertTrue(set(share.share_by_reason).issubset(
            {"GR1", "GR2", "GR3", "GR4", "GR5", "GR6", "GR7", "GR8"}))


if __name__ == "__main__":
    unittest.main()
