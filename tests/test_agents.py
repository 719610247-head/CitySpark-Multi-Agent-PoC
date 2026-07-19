from __future__ import annotations

from copy import deepcopy
import unittest

from agents import DataGovernanceAgent as CompatibleDataGovernanceAgent
from cityspark.supervisor import Supervisor
from cityspark.utils import load_json
from cityspark.validation import validate_input


class AgentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.payload = load_json("jianshui_demo.json")
        cls.supervisor = Supervisor()

    def test_data_governance_returns_success_and_provenance(self) -> None:
        result = self.supervisor.data_agent.run(deepcopy(self.payload))
        self.assertEqual(result.status, "success")
        self.assertTrue(result.metrics["provenance_summary"]["synthetic_only"])

    def test_text_agent_returns_evidence_with_required_fields(self) -> None:
        governed = self.supervisor.data_agent.run(deepcopy(self.payload))
        result = self.supervisor.text_agent.run(governed.metrics["normalized_posts"], "synthetic_demo")
        self.assertEqual(result.status, "success")
        self.assertTrue({"id", "time_window", "platform", "text"} <= set(result.evidence[0]))

    def test_vision_agent_returns_success(self) -> None:
        result = self.supervisor.vision_agent.run(self.payload["visual_features"], "synthetic_demo")
        self.assertEqual(result.status, "success")
        self.assertIn("visual_homogeneity_penalty", result.metrics)

    def test_carrying_agent_returns_success(self) -> None:
        result = self.supervisor.capacity_agent.run(self.payload["carrying_metrics"], 78.8, "synthetic_demo")
        self.assertEqual(result.status, "success")
        self.assertTrue(result.metrics["action_mapping"])

    def test_missing_critical_top_level_field_has_readable_error(self) -> None:
        payload = deepcopy(self.payload)
        payload.pop("metadata")
        with self.assertRaisesRegex(ValueError, "metadata"):
            validate_input(payload)

    def test_duplicate_text_is_removed(self) -> None:
        result = self.supervisor.data_agent.run(deepcopy(self.payload))
        self.assertEqual(result.metrics["duplicate_count"], 1)
        self.assertEqual(result.metrics["valid_post_count"], 23)

    def test_behavior_windows_are_sorted(self) -> None:
        payload = deepcopy(self.payload)
        payload["behavior_signals"].reverse()
        result = self.supervisor.data_agent.run(payload)
        self.assertEqual(
            result.metrics["ordered_behavior_windows"],
            ["W-5", "W-4", "W-3", "W-2", "W-1", "W0"],
        )

    def test_top_level_compatibility_export_has_default_config(self) -> None:
        result = CompatibleDataGovernanceAgent().run(deepcopy(self.payload))
        self.assertEqual(result.status, "success")


if __name__ == "__main__":
    unittest.main()
