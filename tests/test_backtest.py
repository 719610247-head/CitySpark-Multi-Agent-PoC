from __future__ import annotations

import unittest

from backtest import run_backtest
from cityspark.utils import load_json


class BacktestTests(unittest.TestCase):
    def test_synthetic_backtest_runs_all_cases(self) -> None:
        result = run_backtest()
        self.assertEqual(result["case_count"], 6)
        self.assertEqual(result["successful_case_count"], 6)
        self.assertEqual(result["failed_cases"], [])

    def test_backtest_cases_are_anonymous_and_synthetic(self) -> None:
        payload = load_json("data/backtest/synthetic_history.json")
        self.assertEqual(payload["data_type"], "synthetic_backtest_demo")
        self.assertTrue(all(case["case_id"].startswith("demo_city_") for case in payload["cases"]))
        self.assertTrue(
            all(case["input"]["metadata"]["data_type"] == "synthetic_backtest_demo" for case in payload["cases"])
        )

    def test_backtest_metrics_are_bounded(self) -> None:
        result = run_backtest()
        self.assertTrue(0 <= result["stage_agreement"] <= 100)
        self.assertTrue(0 <= result["overload_level_agreement"] <= 100)
        self.assertGreaterEqual(result["potential_mae"], 0)


if __name__ == "__main__":
    unittest.main()
