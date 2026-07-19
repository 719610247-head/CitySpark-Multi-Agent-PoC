"""Stable JSON-serializable data contracts for CitySpark v1.1."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass
class AgentResult:
    agent_name: str
    status: str
    summary: str
    metrics: dict[str, Any]
    evidence: list[Any]
    confidence: float
    limitations: list[str]
    input_data_type: str
    algorithm_version: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class WorkflowResult:
    project: str
    version: str
    run_id: str
    city: str
    data_type: str
    disclaimer: str
    formula_trace: dict[str, Any]
    agent_results: list[dict[str, Any]]
    potential_score: float
    carrying_capacity_score: float
    overload_risk_score: float
    city_stage: str
    conflict_flags: list[dict[str, str]]
    scenario_analysis: list[dict[str, Any]]
    final_decision: str
    recommended_actions: list[str]
    evidence_chain: list[dict[str, Any]]
    limitations: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
