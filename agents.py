"""Backward-compatible exports for the modular CitySpark v1.1 package."""

from pathlib import Path
from typing import Any

from cityspark.agents import (
    CarryingCapacityAgent as _CarryingCapacityAgent,
    DataGovernanceAgent as _DataGovernanceAgent,
    TextInsightAgent as _TextInsightAgent,
    VisionUnderstandingAgent as _VisionUnderstandingAgent,
)
from cityspark.models import AgentResult
from cityspark.utils import clamp, load_json, mean, round1, window_order
from cityspark.validation import require_fields


_ROOT = Path(__file__).resolve().parent


def _configs() -> tuple[dict[str, Any], dict[str, Any]]:
    return (
        load_json(_ROOT / "config" / "scoring_weights.json"),
        load_json(_ROOT / "config" / "keyword_rules.json"),
    )


class DataGovernanceAgent(_DataGovernanceAgent):
    def __init__(self, behavior_weights: dict[str, float] | None = None, algorithm_version: str | None = None) -> None:
        scoring, _ = _configs()
        super().__init__(behavior_weights or scoring["behavior"], algorithm_version or scoring["algorithm_version"])


class TextInsightAgent(_TextInsightAgent):
    def __init__(self, rules: dict[str, Any] | None = None, weights: dict[str, float] | None = None) -> None:
        scoring, default_rules = _configs()
        super().__init__(rules or default_rules, weights or scoring["text"])

    def run(self, normalized_posts: list[dict[str, Any]], input_data_type: str = "synthetic_demo") -> AgentResult:
        return super().run(normalized_posts, input_data_type)


class VisionUnderstandingAgent(_VisionUnderstandingAgent):
    def __init__(self, config: dict[str, float] | None = None, algorithm_version: str | None = None) -> None:
        scoring, _ = _configs()
        super().__init__(config or scoring["vision"], algorithm_version or scoring["algorithm_version"])

    def run(self, visual_features: list[dict[str, Any]], input_data_type: str = "synthetic_demo") -> AgentResult:
        return super().run(visual_features, input_data_type)


class CarryingCapacityAgent(_CarryingCapacityAgent):
    def __init__(
        self,
        carrying_weights: dict[str, float] | None = None,
        risk_weights: dict[str, float] | None = None,
        algorithm_version: str | None = None,
    ) -> None:
        scoring, _ = _configs()
        super().__init__(
            carrying_weights or scoring["carrying"],
            risk_weights or scoring["overload_risk"],
            algorithm_version or scoring["algorithm_version"],
        )

    def run(
        self,
        metrics: dict[str, Any],
        potential_score: float,
        input_data_type: str = "synthetic_demo",
    ) -> AgentResult:
        return super().run(metrics, potential_score, input_data_type)

__all__ = [
    "AgentResult",
    "DataGovernanceAgent",
    "TextInsightAgent",
    "VisionUnderstandingAgent",
    "CarryingCapacityAgent",
    "clamp",
    "round1",
    "mean",
    "window_order",
    "require_fields",
]
