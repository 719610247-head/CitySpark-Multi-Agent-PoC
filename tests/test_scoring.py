from __future__ import annotations

import unittest

from cityspark.scoring import (
    calculate_carrying,
    calculate_overload_risk,
    calculate_potential,
    scenario_analysis,
)
from cityspark.utils import load_json
from cityspark.validation import validate_scoring_config


class ScoringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.config = load_json("config/scoring_weights.json")

    def test_configured_weight_groups_sum_to_one(self) -> None:
        validate_scoring_config(self.config)
        for name in ("potential", "behavior", "text", "carrying", "overload_risk"):
            self.assertAlmostEqual(sum(self.config[name].values()), 1.0)

    def test_potential_formula(self) -> None:
        signals = {"text_signal_score": 80, "visual_signal_score": 70, "behavior_signal_score": 60}
        self.assertEqual(calculate_potential(signals, self.config["potential"]), 71.0)

    def test_carrying_formula(self) -> None:
        metrics = {key: 60 for key in self.config["carrying"]}
        self.assertEqual(calculate_carrying(metrics, self.config["carrying"]), 60.0)

    def test_overload_risk_formula(self) -> None:
        score = calculate_overload_risk(80, 70, 30, self.config["overload_risk"])
        self.assertEqual(score, 45.0)

    def test_scenario_risk_order_is_monotonic(self) -> None:
        results = scenario_analysis(78.8, 68, 32, self.config["scenarios"], self.config["overload_risk"])
        risks = [item["overload_risk"] for item in results]
        self.assertLess(risks[0], risks[1])
        self.assertLess(risks[1], risks[2])


if __name__ == "__main__":
    unittest.main()
