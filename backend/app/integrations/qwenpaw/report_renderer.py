"""Deterministic Markdown report rendering from validated structured data.

These functions take validated schema objects (from report_schema.py)
and produce clean, consistent Markdown reports for frontend display.

Following the structured delivery plan: Backend renders Markdown from validated JSON,
frontend never sees raw QwenPaw output.
"""

from typing import Any

from app.integrations.qwenpaw.report_schema import ResumeScreeningResultV1, InterviewEvaluationResultV1


# ──────────────────────────────────────────────
#  Display maps
# ──────────────────────────────────────────────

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
    "next_round": "建议进入复试",
    "pending": "待定",
    "not_recommend": "不推荐",
}


def _fmt_classification(val: str) -> str:
    return _CLASSIFICATION_MAP.get(val, val)


def _fmt_resume_recommendation(val: str) -> str:
    return _RESUME_RECOMMENDATION_MAP.get(val, val)


def _fmt_interview_recommendation(val: str) -> str:
    return _INTERVIEW_RECOMMENDATION_MAP.get(val, val)


# ──────────────────────────────────────────────
#  List / table helpers
# ──────────────────────────────────────────────

def _bullet_list(items: list[str], fallback: str = "暂无") -> str:
    if not items:
        return fallback
    return "\n".join(f"- {item}" for item in items)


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
        f"| {e.get('type', '')} | {e.get('quote', '')} | {e.get('reason', '')} |"
        for e in evidence
    )


# ──────────────────────────────────────────────
#  Main renderers
# ──────────────────────────────────────────────

def render_resume_report(result: dict[str, Any]) -> str:
    """Render a validated resume screening result into a Markdown report.

    Accepts a dict (from ResumeScreeningResultV1.model_dump()) for flexibility
    — caller can pass validated data or a raw dict with fallback handling.
    """
    classification = _fmt_classification(result.get("classification", ""))
    recommendation = _fmt_resume_recommendation(result.get("recommendation", ""))

    position_match = result.get("position_match") or {}
    total_score = result.get("total_score", "")

    highlights = _bullet_list(result.get("highlights", []))
    risk_points = _bullet_list(result.get("risk_points", []))
    interview_focus = _bullet_list(result.get("interview_focus", []))

    score_rows = _score_rows(result.get("scores", []))
    evidence_rows = _evidence_rows(result.get("evidence", []))

    return f"""## 简历分析报告

### 候选人概览

{result.get("candidate_summary", "")}

### 综合结论

- 名单结论：{classification}
- 推进建议：{recommendation}
- 综合评分：{total_score} 分

### 岗位匹配度

评分：{position_match.get("score", "")} / 100

{position_match.get("comment", "")}

### 核心优势

{highlights}

### 风险点 / 待验证点

{risk_points}

### 评分明细

| 维度 | 分数 | 说明 |
|---|---:|---|
{score_rows}

### 面试追问建议

{interview_focus}

### 判断依据

| 来源 | 原文摘录 | 支撑判断 |
|---|---|---|
{evidence_rows}
"""


def render_interview_report(result: dict[str, Any]) -> str:
    """Render a validated interview evaluation result into a Markdown report."""
    recommendation = _fmt_interview_recommendation(result.get("recommendation", ""))
    total_score = result.get("total_score", "")

    highlights = _bullet_list(result.get("highlights", []))
    risk_points = _bullet_list(result.get("risk_points", []))
    interview_focus = _bullet_list(result.get("interview_focus", []))

    score_rows = _score_rows(result.get("scores", []))
    evidence_rows = _evidence_rows(result.get("evidence", []))

    return f"""## 面试评价报告

### 面试表现概览

{result.get("candidate_summary", "")}

### 综合结论

- 面试结论：{recommendation}
- 综合评分：{total_score} 分

### 核心亮点

{highlights}

### 风险点 / 待验证点

{risk_points}

### 评分明细

| 维度 | 分数 | 说明 |
|---|---:|---|
{score_rows}

### 后续关注点

{interview_focus}

### 判断依据

| 来源 | 原文摘录 | 支撑判断 |
|---|---|---|
{evidence_rows}
"""
