"""Input and configuration validation with readable failures."""

from __future__ import annotations

from typing import Any, Iterable


ALLOWED_DATA_TYPES = {"synthetic_demo", "synthetic_backtest_demo"}
EXPECTED_WINDOWS = {"W-5", "W-4", "W-3", "W-2", "W-1", "W0"}


def require_fields(payload: dict[str, Any], fields: Iterable[str], context: str) -> None:
    missing = [field for field in fields if field not in payload]
    if missing:
        raise ValueError(f"{context} 缺少必需字段: {', '.join(missing)}")


def validate_input(payload: dict[str, Any]) -> None:
    require_fields(payload, ("metadata", "posts", "visual_features", "behavior_signals", "carrying_metrics"), "输入数据")
    metadata = payload["metadata"]
    if not isinstance(metadata, dict):
        raise ValueError("metadata 必须是对象")
    require_fields(metadata, ("city", "observation_window", "data_type", "disclaimer"), "metadata")
    if metadata["data_type"] not in ALLOWED_DATA_TYPES:
        raise ValueError(
            "data_type 必须为 synthetic_demo 或 synthetic_backtest_demo，"
            f"当前为 {metadata['data_type']!r}"
        )
    for field in ("posts", "visual_features", "behavior_signals"):
        if not isinstance(payload[field], list) or not payload[field]:
            raise ValueError(f"{field} 必须是非空列表")
    if not isinstance(payload["carrying_metrics"], dict):
        raise ValueError("carrying_metrics 必须是对象")


def validate_weight_group(group: dict[str, Any], name: str) -> None:
    if not isinstance(group, dict) or not group:
        raise ValueError(f"权重组 {name} 必须是非空对象")
    total = sum(float(value) for value in group.values())
    if abs(total - 1.0) > 1e-9:
        raise ValueError(f"权重组 {name} 之和必须为 1，当前为 {total}")


def validate_scoring_config(config: dict[str, Any]) -> None:
    require_fields(
        config,
        ("algorithm_version", "potential", "behavior", "text", "vision", "carrying", "overload_risk", "scenarios"),
        "scoring_weights",
    )
    for name in ("potential", "behavior", "text", "carrying", "overload_risk"):
        validate_weight_group(config[name], name)
    vision_weights = {
        key: config["vision"][key]
        for key in ("average_uniqueness", "average_replicability", "symbol_coherence")
    }
    validate_weight_group(vision_weights, "vision")
    if set(config["scenarios"]) != {"conservative", "baseline", "rapid_growth"}:
        raise ValueError("scenarios 必须恰好包含 conservative、baseline、rapid_growth")
