"""Config-driven Chinese keyword rules for explainable text insight."""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any

from ..models import AgentResult
from ..utils import clamp, mean, round1, window_order
from ..validation import require_fields


class TextInsightAgent:
    def __init__(self, rules: dict[str, Any], weights: dict[str, float]) -> None:
        self.rules = rules
        self.weights = weights

    def run(self, normalized_posts: list[dict[str, Any]], input_data_type: str) -> AgentResult:
        if not normalized_posts:
            raise ValueError("TextInsightAgent 收到的 normalized_posts 为空")
        topics = self.rules["topics"]
        stage_keywords = self.rules["intent_stages"]
        stage_scores = self.rules["intent_stage_scores"]
        positive_keywords = self.rules["positive_signals"]
        risk_keywords = self.rules["risk_signals"]
        topic_frequency: Counter[str] = Counter()
        topic_by_window: dict[str, Counter[str]] = defaultdict(Counter)
        stage_distribution: Counter[str] = Counter({stage: 0 for stage in stage_keywords})
        positive_posts = 0
        risk_posts = 0
        scored_posts: list[dict[str, Any]] = []

        for post in normalized_posts:
            require_fields(post, ("id", "platform", "time_window", "text"), "normalized_post")
            text = str(post["text"])
            for topic in topics:
                count = text.count(topic)
                if count:
                    topic_frequency[topic] += count
                    topic_by_window[post["time_window"]][topic] += count
            matched_stages = [
                stage for stage, keywords in stage_keywords.items() if any(keyword in text for keyword in keywords)
            ]
            for stage in matched_stages:
                stage_distribution[stage] += 1
            intent_score = max((float(stage_scores[stage]) for stage in matched_stages), default=0.0)
            positive = any(keyword in text for keyword in positive_keywords)
            risk = any(keyword in text for keyword in risk_keywords)
            positive_posts += int(positive)
            risk_posts += int(risk)
            scored_posts.append(
                {**post, "intent_score": intent_score, "matched_stages": matched_stages, "risk_signal": risk}
            )

        ordered = sorted(scored_posts, key=lambda post: window_order(post["time_window"]))
        early = [post for post in ordered if window_order(post["time_window"]) <= -3]
        recent = [post for post in ordered if window_order(post["time_window"]) >= -2]
        early_intent = mean(post["intent_score"] for post in early)
        recent_intent = mean(post["intent_score"] for post in recent)
        intent_strength = mean(post["intent_score"] for post in ordered)
        narrative_growth = clamp(50.0 + recent_intent - early_intent)
        positive_signal_ratio = 100.0 * positive_posts / len(ordered)
        risk_signal_ratio = 100.0 * risk_posts / len(ordered)
        text_signal_score = clamp(
            intent_strength * float(self.weights["intent_strength"])
            + narrative_growth * float(self.weights["narrative_growth"])
            + positive_signal_ratio * float(self.weights["positive_signal_ratio"])
        )
        evidence_candidates = sorted(
            scored_posts,
            key=lambda post: (post["intent_score"], window_order(post["time_window"]), not post["risk_signal"]),
            reverse=True,
        )[:5]

        return AgentResult(
            agent_name="TextInsightAgent",
            status="success",
            summary="文本从审美种草逐步转向路线、住宿、价格与预订等可执行旅行意图。",
            metrics={
                "topic_frequency": dict(topic_frequency.most_common()),
                "topic_by_window": {
                    window: dict(topic_by_window.get(window, {}))
                    for window in ("W-5", "W-4", "W-3", "W-2", "W-1", "W0")
                },
                "intent_stage_distribution": dict(stage_distribution),
                "early_intent_average": round1(early_intent),
                "recent_intent_average": round1(recent_intent),
                "narrative_growth": round1(narrative_growth),
                "intent_strength": round1(intent_strength),
                "positive_signal_ratio": round1(positive_signal_ratio),
                "risk_signal_ratio": round1(risk_signal_ratio),
                "text_signal_score": round1(text_signal_score),
            },
            evidence=[
                {
                    "id": post["id"],
                    "time_window": post["time_window"],
                    "platform": post["platform"],
                    "text": post["text"],
                    "intent_stage": post["matched_stages"],
                }
                for post in evidence_candidates
            ],
            confidence=0.82,
            limitations=[
                "这是规则型语义 PoC；正式版本应接入语言模型，并以人工标注样本验证语义判断。"
            ],
            input_data_type=input_data_type,
            algorithm_version=self.rules["algorithm_version"],
        )
