"""Command-line entry point for CitySpark Multi-Agent Workflow PoC v1.1."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from cityspark.supervisor import PROJECT_NAME, Supervisor
from cityspark.utils import save_json


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_INPUT = BASE_DIR / "jianshui_demo.json"
DEFAULT_OUTPUT = BASE_DIR / "result.json"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="运行 CitySpark 多智能体工作流概念验证")
    parser.add_argument("--input", default=str(DEFAULT_INPUT), help="输入 JSON 路径")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="输出 JSON 路径")
    parser.add_argument("--show-formulas", action="store_true", help="打印配置权重与公式追踪")
    return parser


def print_summary(result: dict[str, Any], show_formulas: bool = False) -> None:
    agents = {item["agent_name"]: item for item in result["agent_results"]}
    governance = agents["DataGovernanceAgent"]["metrics"]
    text = agents["TextInsightAgent"]["metrics"]
    vision = agents["VisionUnderstandingAgent"]["metrics"]
    capacity = agents["CarryingCapacityAgent"]["metrics"]
    print("=" * 62)
    print(f"{PROJECT_NAME} · v{result['version']}")
    print(f"城市：{result['city']}  |  数据：{result['data_type']}")
    print("=" * 62)
    print(f"[数据治理 Agent] 有效文本 {governance['valid_post_count']} · 完整度 {governance['completeness_score']:.1f} · 行为信号 {governance['behavior_signal_score']:.1f}")
    print(f"[文本洞察 Agent] 文本信号 {text['text_signal_score']:.1f} · 近期意图 {text['recent_intent_average']:.1f}")
    print(f"[视觉理解 Agent] 视觉信号 {vision['visual_signal_score']:.1f} · 饱和度 {vision['average_saturation']:.1f}")
    print(f"[城市承载 Agent] 承载力 {capacity['carrying_capacity_score']:.1f} · 过载风险 {capacity['overload_risk_score']:.1f}")
    print("\n[Supervisor] 最终判断")
    print(f"增长潜力：{result['potential_score']:.1f}")
    print(f"城市阶段：{result['city_stage']}")
    print(f"冲突标记：{', '.join(flag['code'] for flag in result['conflict_flags']) or '无'}")
    print(f"建议：{result['final_decision']}")
    print("\n情景压力测试：")
    for scenario in result["scenario_analysis"]:
        print(
            f"- {scenario['scenario_name']}：潜力 {scenario['adjusted_potential']:.1f}，"
            f"压力 {scenario['adjusted_carrying_pressure']:.1f}，风险 {scenario['overload_risk']:.1f}"
        )
    if show_formulas:
        print("\n公式追踪：")
        for name, trace in result["formula_trace"].items():
            if isinstance(trace, dict) and "result" in trace:
                print(f"- {name}: inputs={trace['inputs']} weights={trace['weights']} result={trace['result']}")
    print("\n注意：以上均为 synthetic_demo PoC 样例结果，不构成真实城市预测。")
    print("=" * 62)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = Supervisor().run_from_file(args.input, args.output)
        if Path(args.output).resolve() == DEFAULT_OUTPUT.resolve():
            save_json(result, BASE_DIR / "docs" / "data" / "result.json")
    except (FileNotFoundError, ValueError, TypeError, KeyError, AssertionError) as error:
        print(f"运行失败：{error}")
        return 1
    print_summary(result, show_formulas=args.show_formulas)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
