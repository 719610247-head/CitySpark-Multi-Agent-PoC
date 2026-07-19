"""Synthetic batch backtest interface demonstration for CitySpark v1.1."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from cityspark.scoring import overload_level
from cityspark.supervisor import PROJECT_NAME, Supervisor
from cityspark.utils import load_json, mean, round1, save_json


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_INPUT = BASE_DIR / "data" / "backtest" / "synthetic_history.json"
DEFAULT_OUTPUT = BASE_DIR / "backtest_result.json"
BACKTEST_DISCLAIMER = (
    "该部分仅验证历史回测接口、批量运行和评价流程是否可用。"
    "由于当前使用 synthetic_backtest_demo，该结果不能作为模型预测准确率、"
    "泛化能力或商业有效性的证据。"
)


def run_backtest(input_path: str | Path = DEFAULT_INPUT) -> dict[str, Any]:
    payload = load_json(input_path)
    if payload.get("data_type") != "synthetic_backtest_demo":
        raise ValueError("回测文件 data_type 必须是 synthetic_backtest_demo")
    cases = payload.get("cases")
    if not isinstance(cases, list) or not 6 <= len(cases) <= 8:
        raise ValueError("回测文件必须包含 6-8 个匿名演示案例")

    supervisor = Supervisor()
    case_results: list[dict[str, Any]] = []
    failed_cases: list[dict[str, str]] = []
    stage_matches = 0
    overload_matches = 0
    potential_errors: list[float] = []

    for case in cases:
        case_id = case.get("case_id", "unknown")
        try:
            if not str(case_id).startswith("demo_city_"):
                raise ValueError("case_id 必须使用 demo_city_XX 匿名命名")
            result = supervisor.run(case["input"])
            predicted_overload = overload_level(result["overload_risk_score"])
            stage_match = result["city_stage"] == case["synthetic_observed_stage"]
            overload_match = predicted_overload == case["synthetic_observed_overload_level"]
            stage_matches += int(stage_match)
            overload_matches += int(overload_match)
            if "synthetic_observed_potential" in case:
                error = abs(result["potential_score"] - float(case["synthetic_observed_potential"]))
                potential_errors.append(error)
            else:
                error = None
            case_results.append(
                {
                    "case_id": case_id,
                    "data_type": "synthetic_backtest_demo",
                    "predicted_stage": result["city_stage"],
                    "synthetic_observed_stage": case["synthetic_observed_stage"],
                    "stage_match": stage_match,
                    "predicted_potential": result["potential_score"],
                    "synthetic_observed_potential": case.get("synthetic_observed_potential"),
                    "absolute_potential_error": round1(error) if error is not None else None,
                    "predicted_overload_level": predicted_overload,
                    "synthetic_observed_overload_level": case["synthetic_observed_overload_level"],
                    "overload_level_match": overload_match,
                }
            )
        except (KeyError, TypeError, ValueError, AssertionError) as error:
            failed_cases.append({"case_id": str(case_id), "error": str(error)})

    successful = len(case_results)
    result = {
        "project": PROJECT_NAME,
        "version": "1.1.0",
        "data_type": "synthetic_backtest_demo",
        "disclaimer": BACKTEST_DISCLAIMER,
        "case_count": len(cases),
        "successful_case_count": successful,
        "stage_agreement": round1(100.0 * stage_matches / successful) if successful else 0.0,
        "potential_mae": round1(mean(potential_errors)) if potential_errors else None,
        "overload_level_agreement": round1(100.0 * overload_matches / successful) if successful else 0.0,
        "failed_cases": failed_cases,
        "case_results": case_results,
        "interpretation": (
            "指标只说明 synthetic 案例上的批量接口与评价代码可以运行，"
            "不得表述为真实预测准确率。"
        ),
    }
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="运行 CitySpark synthetic 历史回测框架演示")
    parser.add_argument("--input", default=str(DEFAULT_INPUT), help="synthetic history JSON 路径")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="回测结果 JSON 路径")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = run_backtest(args.input)
        save_json(result, args.output)
        if Path(args.output).resolve() == DEFAULT_OUTPUT.resolve():
            save_json(result, BASE_DIR / "docs" / "data" / "backtest_result.json")
    except (FileNotFoundError, ValueError, TypeError, KeyError, AssertionError) as error:
        print(f"回测运行失败：{error}")
        return 1
    print("=" * 62)
    print("CitySpark synthetic 历史回测框架演示")
    print(f"案例数：{result['case_count']}  |  成功：{result['successful_case_count']}")
    print(f"阶段一致率：{result['stage_agreement']:.1f}%（不是预测准确率）")
    print(f"潜力 MAE：{result['potential_mae']:.1f}")
    print(f"过载等级一致率：{result['overload_level_agreement']:.1f}%")
    print(f"失败案例：{len(result['failed_cases'])}")
    print(BACKTEST_DISCLAIMER)
    print("=" * 62)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
