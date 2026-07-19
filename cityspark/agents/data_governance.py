"""Data validation, normalization, deduplication and provenance summary."""

from __future__ import annotations

from collections import Counter
import re
import unicodedata
from typing import Any

from ..models import AgentResult
from ..utils import clamp, mean, round1, window_order
from ..validation import EXPECTED_WINDOWS, require_fields


class DataGovernanceAgent:
    POST_FIELDS = ("id", "platform", "time_window", "text", "likes", "saves", "comments")
    CRITICAL_POST_FIELDS = ("id", "platform", "time_window", "text")
    BEHAVIOR_FIELDS = (
        "search_index",
        "collection_index",
        "route_query_index",
        "accommodation_intent_index",
        "booking_intent_index",
    )
    PLATFORM_ALIASES = {
        "xhs": "xhs_demo",
        "xiaohongshu_demo": "xhs_demo",
        "xhs_demo": "xhs_demo",
        "douyin": "douyin_demo",
        "douyin_demo": "douyin_demo",
        "dianping": "dianping_demo",
        "dianping_demo": "dianping_demo",
        "qunar": "qunar_demo",
        "qunar_demo": "qunar_demo",
    }

    def __init__(self, behavior_weights: dict[str, float], algorithm_version: str) -> None:
        self.behavior_weights = behavior_weights
        self.algorithm_version = algorithm_version

    @staticmethod
    def _normalized_text(text: str) -> str:
        normalized = unicodedata.normalize("NFKC", text).lower()
        return re.sub(r"[\W_]+", "", normalized, flags=re.UNICODE)

    def run(self, payload: dict[str, Any]) -> AgentResult:
        metadata = payload["metadata"]
        posts = payload["posts"]
        data_type = metadata["data_type"]
        missing_field_count = 0
        duplicate_count = 0
        normalized_posts: list[dict[str, Any]] = []
        anomalies: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        seen_texts: set[str] = set()

        for index, raw_post in enumerate(posts, start=1):
            if not isinstance(raw_post, dict):
                anomalies.append({"record": index, "type": "INVALID_RECORD", "detail": "记录不是对象，已跳过"})
                continue
            missing = [field for field in self.POST_FIELDS if raw_post.get(field) in (None, "")]
            missing_field_count += len(missing)
            critical_missing = [field for field in self.CRITICAL_POST_FIELDS if field in missing]
            if critical_missing:
                anomalies.append(
                    {
                        "record": raw_post.get("id", index),
                        "type": "MISSING_CRITICAL_FIELDS",
                        "detail": f"缺少 {', '.join(critical_missing)}，已跳过",
                    }
                )
                continue

            post = dict(raw_post)
            for optional in ("likes", "saves", "comments"):
                if post.get(optional) in (None, ""):
                    post[optional] = 0
                    anomalies.append(
                        {
                            "record": post["id"],
                            "type": "MISSING_OPTIONAL_FIELD",
                            "detail": f"{optional} 缺失，按 0 处理",
                        }
                    )
            platform_key = str(post["platform"]).strip().lower()
            post["platform"] = self.PLATFORM_ALIASES.get(platform_key, platform_key)
            post["text"] = " ".join(str(post["text"]).split())
            post_id = str(post["id"])
            text_key = self._normalized_text(post["text"])
            if post_id in seen_ids or text_key in seen_texts:
                duplicate_count += 1
                anomalies.append(
                    {"record": post_id, "type": "DUPLICATE", "detail": "ID 或规范化文本重复，已去重"}
                )
                continue
            seen_ids.add(post_id)
            seen_texts.add(text_key)
            normalized_posts.append(post)

        if not normalized_posts:
            raise ValueError("治理后没有可用文本记录；请检查 id、platform、time_window 和 text")

        behavior_rows = payload["behavior_signals"]
        for index, row in enumerate(behavior_rows, start=1):
            require_fields(row, ("time_window", *self.BEHAVIOR_FIELDS), f"behavior_signals[{index}]")
        windows = {row["time_window"] for row in behavior_rows}
        if windows != EXPECTED_WINDOWS or len(behavior_rows) != 6:
            raise ValueError("behavior_signals 必须且只能覆盖 W-5、W-4、W-3、W-2、W-1、W0")
        ordered_behavior = sorted(behavior_rows, key=lambda row: window_order(row["time_window"]))
        early_values = [float(ordered_behavior[0][field]) for field in self.BEHAVIOR_FIELDS]
        recent_values = [float(ordered_behavior[-1][field]) for field in self.BEHAVIOR_FIELDS]
        early_mean = mean(early_values)
        recent_mean = mean(recent_values)
        behavior_growth = ((recent_mean - early_mean) / early_mean * 100.0) if early_mean else 0.0
        behavior_signal_score = clamp(
            recent_mean * float(self.behavior_weights["recent_level"])
            + clamp(behavior_growth) * float(self.behavior_weights["relative_growth"])
        )

        total_expected = len(posts) * len(self.POST_FIELDS)
        completeness_score = (
            100.0 * (total_expected - missing_field_count) / total_expected if total_expected else 0.0
        )
        source_counts = Counter(post["platform"] for post in normalized_posts)
        confidence = clamp(
            completeness_score / 100.0 * (1.0 - duplicate_count / max(1, len(posts)) * 0.1),
            0.0,
            1.0,
        )
        provenance = {
            "data_type": data_type,
            "observation_window": metadata["observation_window"],
            "input_post_count": len(posts),
            "valid_post_count": len(normalized_posts),
            "platform_count": len(source_counts),
            "source_count": dict(sorted(source_counts.items())),
            "synthetic_only": True,
        }

        return AgentResult(
            agent_name="DataGovernanceAgent",
            status="success",
            summary=f"治理 {len(posts)} 条样例文本，去除 {duplicate_count} 条重复，保留 {len(normalized_posts)} 条。",
            metrics={
                "valid_post_count": len(normalized_posts),
                "duplicate_count": duplicate_count,
                "missing_field_count": missing_field_count,
                "source_count": dict(sorted(source_counts.items())),
                "completeness_score": round1(completeness_score),
                "behavior_signal_score": round1(behavior_signal_score),
                "behavior_growth": round1(behavior_growth),
                "ordered_behavior_windows": [row["time_window"] for row in ordered_behavior],
                "normalized_posts": normalized_posts,
                "provenance_summary": provenance,
                "anomalies": anomalies,
            },
            evidence=[
                provenance,
                {
                    "behavior_change": {
                        "from": "W-5",
                        "to": "W0",
                        "early_average": round1(early_mean),
                        "recent_average": round1(recent_mean),
                        "growth_percent": round1(behavior_growth),
                    }
                },
            ],
            confidence=round(confidence, 2),
            limitations=[
                "仅验证合成数据的结构与内部一致性，未验证真实平台来源。",
                "行为热度由 synthetic 指数的近期水平与相对增幅加权得到。",
            ],
            input_data_type=data_type,
            algorithm_version=self.algorithm_version,
        )
