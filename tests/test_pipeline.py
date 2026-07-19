from __future__ import annotations

import json
import unittest

from cityspark.supervisor import Supervisor
from cityspark.utils import load_json


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.payload = load_json("jianshui_demo.json")
        cls.supervisor = Supervisor()

    def test_four_agents_succeed_and_scores_are_bounded(self) -> None:
        result = self.supervisor.run(self.payload)
        self.assertEqual(len(result["agent_results"]), 4)
        self.assertTrue(all(item["status"] == "success" for item in result["agent_results"]))
        for key in ("potential_score", "carrying_capacity_score", "overload_risk_score"):
            self.assertTrue(0 <= result[key] <= 100)

    def test_result_is_json_serializable_and_evidence_is_present(self) -> None:
        result = self.supervisor.run(self.payload)
        self.assertTrue(result["evidence_chain"])
        json.dumps(result, ensure_ascii=False)

    def test_core_scores_are_stable_across_runs(self) -> None:
        first = self.supervisor.run(self.payload)
        second = self.supervisor.run(self.payload)
        keys = ("potential_score", "carrying_capacity_score", "overload_risk_score")
        self.assertEqual({key: first[key] for key in keys}, {key: second[key] for key in keys})

    def test_required_v11_fields_exist(self) -> None:
        result = self.supervisor.run(self.payload)
        required = {"version", "formula_trace", "conflict_flags", "scenario_analysis", "limitations"}
        self.assertTrue(required <= set(result))


if __name__ == "__main__":
    unittest.main()
