"""Lightweight Supervisor for the four-agent CitySpark workflow."""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any

from .agents import (
    CarryingCapacityAgent,
    DataGovernanceAgent,
    TextInsightAgent,
    VisionUnderstandingAgent,
)
from .models import WorkflowResult
from .scoring import calculate_potential, city_stage, scenario_analysis
from .utils import load_json, save_json
from .validation import validate_input, validate_scoring_config


PROJECT_NAME = "CitySpark Multi-Agent Workflow PoC"
PROJECT_VERSION = "1.1.0"


class Supervisor:
    """Validate, orchestrate, explain and serialize one CitySpark analysis."""

    def __init__(
        self,
        scoring_path: str | Path | None = None,
        keyword_path: str | Path | None = None,
    ) -> None:
        project_root = Path(__file__).resolve().parents[1]
        self.scoring_path = Path(scoring_path or project_root / "config" / "scoring_weights.json")
        self.keyword_path = Path(keyword_path or project_root / "config" / "keyword_rules.json")
        self.scoring_config = load_json(self.scoring_path)
        self.keyword_rules = load_json(self.keyword_path)
        validate_scoring_config(self.scoring_config)
        version = self.scoring_config["algorithm_version"]
        self.data_agent = DataGovernanceAgent(self.scoring_config["behavior"], version)
        self.text_agent = TextInsightAgent(self.keyword_rules, self.scoring_config["text"])
        self.vision_agent = VisionUnderstandingAgent(self.scoring_config["vision"], version)
        self.capacity_agent = CarryingCapacityAgent(
            self.scoring_config["carrying"], self.scoring_config["overload_risk"], version
        )

    def run_from_file(
        self,
        input_path: str | Path,
        output_path: str | Path | None = None,
    ) -> dict[str, Any]:
        return self.run(load_json(input_path), output_path=output_path)

    def run(
        self,
        payload: dict[str, Any],
        output_path: str | Path | None = None,
    ) -> dict[str, Any]:
        validate_input(payload)
        metadata = payload["metadata"]
        data_type = metadata["data_type"]

        governance = self.data_agent.run(payload)
        text = self.text_agent.run(governance.metrics["normalized_posts"], data_type)
        vision = self.vision_agent.run(payload["visual_features"], data_type)
        signals = {
            "text_signal_score": float(text.metrics["text_signal_score"]),
            "visual_signal_score": float(vision.metrics["visual_signal_score"]),
            "behavior_signal_score": float(governance.metrics["behavior_signal_score"]),
        }
        potential_score = calculate_potential(signals, self.scoring_config["potential"])
        capacity = self.capacity_agent.run(payload["carrying_metrics"], potential_score, data_type)
        carrying_score = float(capacity.metrics["carrying_capacity_score"])
        overload_score = float(capacity.metrics["overload_risk_score"])
        scenarios = scenario_analysis(
            potential_score,
            carrying_score,
            float(capacity.metrics["crowding_pressure"]),
            self.scoring_config["scenarios"],
            self.scoring_config["overload_risk"],
        )
        flags = self._conflict_flags(payload, governance, vision, potential_score, carrying_score)
        actions = self._recommended_actions(capacity, flags)
        stage = city_stage(potential_score)
        formula_trace = self._formula_trace(signals, potential_score, payload, carrying_score, overload_score)
        evidence_chain = self._evidence_chain(
            governance, text, vision, capacity, potential_score, carrying_score, overload_score, stage
        )
        result = WorkflowResult(
            project=PROJECT_NAME,
            version=PROJECT_VERSION,
            run_id=metadata.get("run_id", f"{metadata['city']}-{data_type}-v1.1"),
            city=metadata["city"],
            data_type=data_type,
            disclaimer=metadata["disclaimer"],
            formula_trace=formula_trace,
            agent_results=[asdict(item) for item in (governance, text, vision, capacity)],
            potential_score=potential_score,
            carrying_capacity_score=carrying_score,
            overload_risk_score=overload_score,
            city_stage=stage,
            conflict_flags=flags,
            scenario_analysis=scenarios,
            final_decision=self._final_decision(potential_score, carrying_score),
            recommended_actions=actions,
            evidence_chain=evidence_chain,
            limitations=[
                f"全部输入均为 {data_type}，不代表真实平台抓取结果。",
                "文本洞察使用配置化关键词规则，不包含真实语言模型。",
                "视觉理解只聚合预提取标签，不执行真实图片识别。",
                "分数、情景和回测仅验证工程流程，未验证预测准确率、泛化能力或商业有效性。",
                "示例数据不构成真实城市预测。",
            ],
        ).to_dict()
        self._self_check(result)
        if output_path is not None:
            save_json(result, output_path)
        return result

    def _formula_trace(
        self,
        signals: dict[str, float],
        potential_score: float,
        payload: dict[str, Any],
        carrying_score: float,
        overload_score: float,
    ) -> dict[str, Any]:
        carrying_inputs = {
            key: payload["carrying_metrics"][key] for key in self.scoring_config["carrying"]
        }
        return {
            "config_source": "config/scoring_weights.json",
            "algorithm_version": self.scoring_config["algorithm_version"],
            "potential": {
                "inputs": signals,
                "weights": self.scoring_config["potential"],
                "formula": "Σ signal × configured weight",
                "result": potential_score,
            },
            "carrying_capacity": {
                "inputs": carrying_inputs,
                "weights": self.scoring_config["carrying"],
                "formula": "Σ carrying metric × configured weight",
                "result": carrying_score,
            },
            "overload_risk": {
                "inputs": {
                    "potential_score": potential_score,
                    "capacity_gap": 100.0 - carrying_score,
                    "crowding_pressure": payload["carrying_metrics"]["crowding_pressure"],
                },
                "weights": self.scoring_config["overload_risk"],
                "formula": "0.30×potential + 0.40×capacity_gap + 0.30×crowding",
                "result": overload_score,
            },
        }

    def _conflict_flags(
        self,
        payload: dict[str, Any],
        governance: Any,
        vision: Any,
        potential_score: float,
        carrying_score: float,
    ) -> list[dict[str, str]]:
        flags: list[dict[str, str]] = []

        def add(code: str, explanation: str) -> None:
            flags.append({"code": code, "explanation": explanation})

        if potential_score >= 65 and 60 <= carrying_score < 70:
            add("HIGH_GROWTH_MEDIUM_CAPACITY", "增长信号较强，但承载力仅处于中等区间，应小流量介入。")
        elif potential_score >= 65 and carrying_score < 60:
            add("HIGH_GROWTH_LOW_CAPACITY", "增长信号较强且承载偏低，不应扩大传播。")
        if float(vision.metrics["average_saturation"]) >= float(
            self.scoring_config["vision"]["saturation_threshold"]
        ):
            add("VISUAL_SATURATION_WARNING", "视觉饱和度超过阈值，存在模板化和同质化风险。")
        if float(payload["carrying_metrics"]["price_stability"]) <= 65:
            add("PRICE_STABILITY_WARNING", "价格与旺季稳定性偏弱，需要监测异常波动。")
        if float(payload["carrying_metrics"]["transport_accessibility"]) <= 65:
            add("TRANSPORT_BOTTLENECK", "交通可达性是当前承载短板之一，需要分流与接驳方案。")
        if float(governance.metrics["completeness_score"]) < 95:
            add("DATA_QUALITY_WARNING", "数据完整度低于 95%，结论可信度需要下调。")
        return flags

    @staticmethod
    def _recommended_actions(capacity: Any, flags: list[dict[str, str]]) -> list[str]:
        actions = list(capacity.metrics["action_mapping"])
        actions.extend(
            [
                "面向年轻女性和周末客群开展小流量内容测试。",
                "按周复核路线查询、住宿意图和核心区拥挤反馈。",
            ]
        )
        if any(flag["code"] == "HIGH_GROWTH_LOW_CAPACITY" for flag in flags):
            actions.insert(0, "暂停扩大内容曝光，先完成承载补强。")
        return list(dict.fromkeys(actions))

    @staticmethod
    def _final_decision(potential_score: float, carrying_score: float) -> str:
        if potential_score >= 65 and carrying_score >= 60:
            return "小流量抢跑，优先补齐供给和分流能力"
        if potential_score >= 65:
            return "暂缓扩大传播，先改善城市承载能力"
        if potential_score >= 45 and carrying_score >= 70:
            return "继续观察并进行小规模测试"
        return "暂不进入重点候选"

    @staticmethod
    def _evidence_chain(
        governance: Any,
        text: Any,
        vision: Any,
        capacity: Any,
        potential: float,
        carrying: float,
        risk: float,
        stage: str,
    ) -> list[dict[str, Any]]:
        return [
            {
                "step": 1,
                "agent": "DataGovernanceAgent",
                "finding": f"{governance.metrics['valid_post_count']} 条有效文本，行为信号 {governance.metrics['behavior_signal_score']:.1f}",
            },
            {
                "step": 2,
                "agent": "TextInsightAgent",
                "finding": f"叙事由种草转向计划和预订，文本信号 {text.metrics['text_signal_score']:.1f}",
            },
            {
                "step": 3,
                "agent": "VisionUnderstandingAgent",
                "finding": f"核心符号为 {', '.join(item['symbol'] for item in vision.metrics['top_visual_symbols'][:3])}，视觉信号 {vision.metrics['visual_signal_score']:.1f}",
            },
            {
                "step": 4,
                "agent": "Supervisor",
                "finding": f"配置权重合成增长潜力 {potential:.1f}，城市阶段为{stage}",
            },
            {
                "step": 5,
                "agent": "CarryingCapacityAgent",
                "finding": f"承载力 {carrying:.1f}，过载风险 {risk:.1f}；主要短板为 {', '.join(item['label'] for item in capacity.metrics['bottlenecks'])}",
            },
        ]

    @staticmethod
    def _self_check(result: dict[str, Any]) -> None:
        for key in ("potential_score", "carrying_capacity_score", "overload_risk_score"):
            assert 0 <= result[key] <= 100, f"{key} 必须位于 0-100"
        assert len(result["agent_results"]) == 4, "必须返回四个 Agent 结果"
        assert all(item["status"] == "success" for item in result["agent_results"]), "Agent 执行失败"
        assert result["evidence_chain"], "evidence_chain 不得为空"
        assert len(result["scenario_analysis"]) == 3, "必须返回三个情景"
