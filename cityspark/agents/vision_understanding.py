"""Visual-label aggregation without real image recognition."""

from __future__ import annotations

from collections import Counter
from typing import Any

from ..models import AgentResult
from ..utils import clamp, mean, round1
from ..validation import require_fields


class VisionUnderstandingAgent:
    REQUIRED_FIELDS = (
        "id",
        "time_window",
        "scene_type",
        "visual_symbols",
        "uniqueness_score",
        "replicability_score",
        "saturation_score",
    )

    def __init__(self, config: dict[str, float], algorithm_version: str) -> None:
        self.config = config
        self.algorithm_version = algorithm_version

    def run(self, visual_features: list[dict[str, Any]], input_data_type: str) -> AgentResult:
        if not visual_features:
            raise ValueError("visual_features 必须是非空列表")
        symbols: Counter[str] = Counter()
        scenes: Counter[str] = Counter()
        for index, feature in enumerate(visual_features, start=1):
            require_fields(feature, self.REQUIRED_FIELDS, f"visual_features[{index}]")
            if not isinstance(feature["visual_symbols"], list) or not feature["visual_symbols"]:
                raise ValueError(f"visual_features[{index}].visual_symbols 必须是非空列表")
            symbols.update(feature["visual_symbols"])
            scenes.update([feature["scene_type"]])

        uniqueness = mean(float(item["uniqueness_score"]) for item in visual_features)
        replicability = mean(float(item["replicability_score"]) for item in visual_features)
        saturation = mean(float(item["saturation_score"]) for item in visual_features)
        top_symbols = symbols.most_common(5)
        coherence = 100.0 * sum(count for _, count in top_symbols[:3]) / sum(symbols.values())
        base_score = clamp(
            uniqueness * float(self.config["average_uniqueness"])
            + replicability * float(self.config["average_replicability"])
            + coherence * float(self.config["symbol_coherence"])
        )
        threshold = float(self.config["saturation_threshold"])
        saturation_penalty = max(0.0, saturation - threshold) * float(
            self.config["saturation_penalty_per_point"]
        )
        visual_signal_score = clamp(base_score - saturation_penalty)
        if saturation >= threshold:
            saturation_note = "传播辨识度仍在，但存在视觉模板化和同质化风险。"
        else:
            saturation_note = "视觉饱和度尚未触发同质化警戒线。"

        return AgentResult(
            agent_name="VisionUnderstandingAgent",
            status="success",
            summary=f"核心视觉符号集中于 {', '.join(symbol for symbol, _ in top_symbols[:3])}。{saturation_note}",
            metrics={
                "visual_symbol_frequency": dict(symbols.most_common()),
                "top_visual_symbols": [{"symbol": symbol, "count": count} for symbol, count in top_symbols],
                "dominant_scene_types": [
                    {"scene_type": scene, "count": count} for scene, count in scenes.most_common(3)
                ],
                "average_uniqueness": round1(uniqueness),
                "average_replicability": round1(replicability),
                "average_saturation": round1(saturation),
                "symbol_coherence": round1(coherence),
                "visual_homogeneity_penalty": round1(saturation_penalty),
                "visual_signal_score": round1(visual_signal_score),
            },
            evidence=[{"visual_symbol": symbol, "frequency": count} for symbol, count in top_symbols[:5]],
            confidence=0.78,
            limitations=[
                "本 PoC 只处理预提取视觉标签，不执行真实图片识别；正式版本可接入多模态模型，并用人工标注样本验证。"
            ],
            input_data_type=input_data_type,
            algorithm_version=self.algorithm_version,
        )
