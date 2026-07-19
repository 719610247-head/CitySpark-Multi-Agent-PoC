"""Transparent scoring and scenario formulas."""

from __future__ import annotations

from typing import Any

from .utils import clamp, round1


def weighted_score(values: dict[str, float], weights: dict[str, float]) -> float:
    missing = [key for key in weights if key not in values]
    if missing:
        raise ValueError(f"加权计算缺少指标: {', '.join(missing)}")
    return clamp(sum(float(values[key]) * float(weight) for key, weight in weights.items()))


def calculate_potential(signals: dict[str, float], weights: dict[str, float]) -> float:
    return round1(weighted_score(signals, weights))


def calculate_carrying(metrics: dict[str, float], weights: dict[str, float]) -> float:
    return round1(weighted_score(metrics, weights))


def calculate_overload_risk(
    potential_score: float,
    carrying_capacity_score: float,
    crowding_pressure: float,
    weights: dict[str, float],
) -> float:
    components = {
        "potential_score": float(potential_score),
        "capacity_gap": 100.0 - float(carrying_capacity_score),
        "crowding_pressure": float(crowding_pressure),
    }
    return round1(weighted_score(components, weights))


def city_stage(potential_score: float) -> str:
    if potential_score < 45:
        return "潜伏期"
    if potential_score < 65:
        return "萌芽期"
    if potential_score < 85:
        return "增长期"
    return "快速扩散期"


def overload_level(score: float) -> str:
    if score < 40:
        return "低"
    if score < 60:
        return "中"
    return "高"


def scenario_analysis(
    potential_score: float,
    carrying_capacity_score: float,
    crowding_pressure: float,
    scenario_config: dict[str, dict[str, float]],
    risk_weights: dict[str, float],
) -> list[dict[str, Any]]:
    names = {
        "conservative": "保守传播",
        "baseline": "基准",
        "rapid_growth": "快速扩散",
    }
    recommendations = {
        "conservative": "保持小规模内容测试，优先验证信号稳定性。",
        "baseline": "小流量抢跑，同步补齐住宿供给与分流能力。",
        "rapid_growth": "暂缓放大曝光，启动价格、交通与核心区拥挤预案。",
    }
    results: list[dict[str, Any]] = []
    for key in ("conservative", "baseline", "rapid_growth"):
        config = scenario_config[key]
        adjusted_potential = clamp(potential_score * float(config["potential_multiplier"]))
        growth_delta = max(0.0, adjusted_potential - potential_score)
        adjusted_pressure = clamp(
            crowding_pressure * float(config["pressure_multiplier"]) + growth_delta * 0.35
        )
        risk = calculate_overload_risk(
            adjusted_potential,
            carrying_capacity_score,
            adjusted_pressure,
            risk_weights,
        )
        results.append(
            {
                "scenario_id": key,
                "scenario_name": names[key],
                "adjusted_potential": round1(adjusted_potential),
                "adjusted_carrying_pressure": round1(adjusted_pressure),
                "overload_risk": risk,
                "recommendation": recommendations[key],
                "disclaimer": "情景分析用于压力测试，不是对未来客流的真实预测。",
            }
        )
    return results
