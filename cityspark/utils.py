"""Small standard-library helpers shared by the workflow."""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any, Iterable


def clamp(value: float, minimum: float = 0.0, maximum: float = 100.0) -> float:
    return max(minimum, min(maximum, float(value)))


def round1(value: float) -> float:
    return round(float(value), 1)


def mean(values: Iterable[float]) -> float:
    values = list(values)
    if not values:
        raise ValueError("无法对空数据计算平均值")
    return sum(values) / len(values)


def window_order(window: str) -> int:
    match = re.fullmatch(r"W(?:-(\d+)|0)", str(window))
    if not match:
        raise ValueError(f"无法识别时间窗口: {window!r}，预期 W-5 至 W0")
    return -int(match.group(1)) if match.group(1) else 0


def load_json(path: str | Path) -> dict[str, Any]:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"找不到 JSON 文件: {path}")
    try:
        with path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except json.JSONDecodeError as error:
        raise ValueError(f"JSON 格式无效 {path}: {error}") from error
    if not isinstance(payload, dict):
        raise ValueError(f"JSON 根节点必须是对象: {path}")
    return payload


def save_json(payload: dict[str, Any], path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
