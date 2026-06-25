"""Render deterministic Markdown reports from validated QwenPaw JSON.

QwenPaw may still return its result through a chat stream, but frontend-facing
Markdown must be generated here from schema-validated data. Raw model text is
kept only for debugging.
"""

from typing import Any


_CLASSIFICATION_MAP = {
    "whitelist": "白名单",
    "graylist": "灰名单",
    "blacklist": "黑名单",
}

_RESUME_RECOMMENDATION_MAP = {
    "strong_recommend": "强烈推荐",
    "recommend": "推荐",
    "pending": "待定",
    "not_recommend": "不推荐",
}

_INTERVIEW_RECOMMENDATION_MAP = {
    "pass": "建议通过",
    "next_round": "建议进入下一轮",
    "pending": "待定",
    "not_recommend": "不推荐",
}

_EVIDENCE_TYPE_MAP = {
    "resume": "简历",
    "interview": "面试文本",
}


def _enum_value(value: Any) -> str:
    return str(getattr(value, "value", value) or "")


def _fmt_classification(value: Any) -> str:
    raw = _enum_value(value)
    return _CLASSIFICATION_MAP.get(raw, raw)


def _fmt_resume_recommendation(value: Any) -> str:
    raw = _enum_value(value)
    return _RESUME_RECOMMENDATION_MAP.get(raw, raw)


def _fmt_interview_recommendation(value: Any) -> str:
    raw = _enum_value(value)
    return _INTERVIEW_RECOMMENDATION_MAP.get(raw, raw)


def _fmt_evidence_type(value: Any) -> str:
    raw = _enum_value(value)
    return _EVIDENCE_TYPE_MAP.get(raw, raw)


def _bullet_list(items: list[str], fallback: str = "- 暂无") -> str:
    cleaned = [str(item).strip() for item in items if str(item).strip()]
    if not cleaned:
        return fallback
    return "\n".join(f"- {item}" for item in cleaned)


def _score_rows(scores: list[dict]) -> str:
    if not scores:
        return "| 暂无 | - | 暂无 |"
    return "\n".join(
        f"| {s.get('name', '')} | {s.get('score', '')} / {s.get('max_score', 100)} | {s.get('comment', '')} |"
        for s in scores
    )


def _evidence_rows(evidence: list[dict]) -> str:
    if not evidence:
        return "| 暂无 | 暂无 | 暂无 |"
    return "\n".join(
        f"| {_fmt_evidence_type(e.get('type', ''))} | {e.get('quote', '')} | {e.get('reason', '')} |"
        for e in evidence
    )


def render_resume_report(result: dict[str, Any]) -> str:
    """Render a validated resume screening result into Markdown."""
    classification = _fmt_classification(result.get("classification", ""))
    recommendation = _fmt_resume_recommendation(result.get("recommendation", ""))
    position_match = result.get("position_match") or {}

    return f"""## 简历分析报告

### 候选人概览

{result.get("candidate_summary", "")}

### 综合结论

- 名单结论：{classification}
- 推进建议：{recommendation}
- 综合评分：{result.get("total_score", "")} 分

### 岗位匹配度

评分：{position_match.get("score", "")} / 100

{position_match.get("comment", "")}

### 核心优势

{_bullet_list(result.get("highlights", []))}

### 风险点 / 待验证点

{_bullet_list(result.get("risk_points", []))}

### 评分明细

| 维度 | 分数 | 说明 |
|---|---:|---|
{_score_rows(result.get("scores", []))}

### 面试追问建议

{_bullet_list(result.get("interview_focus", []))}

### 判断依据

| 来源 | 原文摘录 | 支撑判断 |
|---|---|---|
{_evidence_rows(result.get("evidence", []))}
"""


def render_interview_report(result: dict[str, Any]) -> str:
    """Render a validated interview evaluation result into Markdown."""
    recommendation = _fmt_interview_recommendation(result.get("recommendation", ""))

    return f"""## 面试评价报告

### 面试表现概览

{result.get("candidate_summary", "")}

### 综合结论

- 面试结论：{recommendation}
- 综合评分：{result.get("total_score", "")} 分

### 核心亮点

{_bullet_list(result.get("highlights", []))}

### 风险点 / 待验证点

{_bullet_list(result.get("risk_points", []))}

### 评分明细

| 维度 | 分数 | 说明 |
|---|---:|---|
{_score_rows(result.get("scores", []))}

### 后续关注点

{_bullet_list(result.get("interview_focus", []))}

### 判断依据

| 来源 | 原文摘录 | 支撑判断 |
|---|---|---|
{_evidence_rows(result.get("evidence", []))}
"""
