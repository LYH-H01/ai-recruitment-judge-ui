"""Parse qwenpaw API responses into standardized format."""
import json
import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)


def parse_resume_screening_result(raw_result: dict | str) -> dict:
    """Parse and normalize resume screening result."""
    if isinstance(raw_result, str):
        try:
            raw_result = json.loads(raw_result)
        except json.JSONDecodeError:
            logger.warning("Failed to parse resume result as JSON, attempting markdown extraction")
            return _extract_from_markdown(raw_result, "resume_screening")

    # Normalize field names
    result = _normalize_fields(raw_result)
    return result


def parse_interview_evaluation_result(raw_result: dict | str) -> dict:
    """Parse and normalize interview evaluation result."""
    if isinstance(raw_result, str):
        try:
            raw_result = json.loads(raw_result)
        except json.JSONDecodeError:
            logger.warning("Failed to parse interview result as JSON, attempting markdown extraction")
            return _extract_from_markdown(raw_result, "interview_evaluation")

    result = _normalize_fields(raw_result)
    return result


def _normalize_fields(data: dict) -> dict:
    """Map various field naming conventions to standard fields."""
    field_mapping = {
        "classification": ["classification", "class", "结论", "名单", "黑/灰/白", "黑白灰"],
        "recommendation": ["recommendation", "recommend", "建议", "推荐意见"],
        "total_score": ["total_score", "totalScore", "score", "综合评分", "总分", "评分"],
        "report_markdown": ["report_markdown", "report", "报告", "report_text", "analysis"],
    }

    result = {}
    for standard_key, possible_keys in field_mapping.items():
        for key in possible_keys:
            if key in data:
                result[standard_key] = data[key]
                break

    if "scores" in data:
        result["scores"] = data["scores"]

    if "highlights" in data:
        result["highlights"] = data["highlights"] if isinstance(data["highlights"], list) else []
    elif "strengths" in data:
        result["highlights"] = data["strengths"]

    if "risk_points" in data:
        result["risk_points"] = data["risk_points"] if isinstance(data["risk_points"], list) else []
    elif "risks" in data:
        result["risk_points"] = data["risks"]
    elif "weaknesses" in data:
        result["risk_points"] = data["weaknesses"]

    return result


def _extract_from_markdown(text: str, task_type: str) -> dict:
    """Extract structured data from markdown report as fallback."""
    result = {"report_markdown": text}

    # Try to extract classification
    classification_patterns = [
        r"(?:结论|名单|分类)[：:]\s*(黑名单|灰名单|白名单)",
        r"(黑名单|灰名单|白名单)",
    ]
    for pattern in classification_patterns:
        match = re.search(pattern, text)
        if match:
            result["classification"] = match.group(1)
            break

    # Try to extract total score
    score_patterns = [
        r"(?:综合评分|总分|评分)[：:]\s*(\d+)",
        r"评分[：:]\s*(\d+)\s*分",
    ]
    for pattern in score_patterns:
        match = re.search(pattern, text)
        if match:
            try:
                result["total_score"] = int(match.group(1))
            except ValueError:
                pass
            break

    return result
