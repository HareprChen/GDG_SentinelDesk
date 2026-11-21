import unittest

from eval.benchmark_pipeline import percentile95, run_benchmark


def setUpModule():
    from tests.pipeline_fixture import install_pipeline_fixture
    install_pipeline_fixture()


def tearDownModule():
    unittest.doModuleCleanups()


class TestPipelineTiming(unittest.TestCase):
    def test_p95_uses_nearest_rank(self):
        self.assertEqual(percentile95([1, 2, 3, 4, 5]), 5)
        self.assertEqual(percentile95([]), 0.0)

    def test_offline_benchmark_exercises_validation(self):
        report = run_benchmark(20)
        self.assertEqual(report["calls"], 20)
        self.assertLess(report["p95_ms"], 8000)
        self.assertGreater(report["step_p95_ms"]["validate"], 0)

    def test_benchmark_requires_at_least_twenty_calls(self):
        with self.assertRaises(ValueError):
            run_benchmark(19)


if __name__ == "__main__":
    unittest.main()
