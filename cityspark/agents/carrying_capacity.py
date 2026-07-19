"""Config-driven carrying capacity, overload risk and action mapping."""

from __future__ import annotations

from typing import Any

from ..models import AgentResult
from ..scoring import calculate_carrying, calculate_overload_risk
from ..utils import round1
from ..validation import require_fields


class CarryingCapacityAgent:
    LABELS = {
        "accommodation_supply": "住宿供给",
        "price_stability": "价格与旺季稳定性",
        "transport_accessibility": "交通可达性",
        "public_space_capacity": "公共空间容量",
        "service_capacity": "旅游服务能力",
    }
    ACTIONS = {
        "accommodation_supply": "扩展核心区外围住宿伙伴，建立旺季供给清单。",
        "price_stability": "监测住宿价格波动，设置异常涨价预警。",
        "transport_accessibility": "优化到达交通指引并设计古城外分流接驳。",
        "public_space_capacity": "设置核心街巷客流阈值和周边替代路线。",
        "service_capacity": "补充周末服务排班与游客咨询触点。",
    }

    def __init__(
        self,
        carrying_weights: dict[str, float],
        risk_weights: dict[str, float],
        algorithm_version: str,
    ) -> None:
        self.carrying_weights = carrying_weights
        self.risk_weights = risk_weights
        self.algorithm_version = algorithm_version

    def run(self, metrics: dict[str, Any], potential_score: float, input_data_type: str) -> AgentResult:
        require_fields(metrics, (*self.carrying_weights.keys(), "crowding_pressure"), "carrying_metrics")
        for name in (*self.carrying_weights.keys(), "crowding_pressure"):
            value = float(metrics[name])
            if not 0 <= value <= 100:
                raise ValueError(f"carrying_metrics.{name} 必须位于 0-100")
        carrying_score = calculate_carrying(metrics, self.carrying_weights)
        crowding_pressure = float(metrics["crowding_pressure"])
        overload_risk = calculate_overload_risk(
            potential_score, carrying_score, crowding_pressure, self.risk_weights
        )
        ranked = sorted(self.carrying_weights, key=lambda name: float(metrics[name]))
        bottlenecks = [
            {"metric": name, "label": self.LABELS[name], "score": round1(metrics[name])}
            for name in ranked[:3]
        ]
        strengths = [
            {"metric": name, "label": self.LABELS[name], "score": round1(metrics[name])}
            for name in reversed(ranked[-2:])
        ]
        conflict = potential_score >= 65 and carrying_score < 70
        if potential_score >= 65 and carrying_score >= 60:
            decision = "可以小流量抢跑，但需优先补齐供给和分流能力。"
        elif potential_score >= 65:
            decision = "不建议放大传播，应先改善城市承载能力。"
        else:
            decision = "需要观察，暂不进入规模化投入。"

        return AgentResult(
            agent_name="CarryingCapacityAgent",
            status="success",
            summary=decision,
            metrics={
                "carrying_capacity_score": carrying_score,
                "bottlenecks": bottlenecks,
                "strengths": strengths,
                "crowding_pressure": round1(crowding_pressure),
                "overload_risk_score": overload_risk,
                "capacity_conflict": conflict,
                "action_mapping": [self.ACTIONS[item["metric"]] for item in bottlenecks],
            },
            evidence=[
                {"input_metric": name, "value": round1(metrics[name]), "weight": self.carrying_weights.get(name)}
                for name in (*self.carrying_weights.keys(), "crowding_pressure")
            ],
            confidence=0.8,
            limitations=[
                "承载指标是 synthetic 标准化分值，未接入实时房量、交通、价格或客诉数据。",
                "过载风险用于规则压力测试，不代表真实风险概率。",
            ],
            input_data_type=input_data_type,
            algorithm_version=self.algorithm_version,
        )
