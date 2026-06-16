"""
[DEPRECATED] Parse QwenPaw responses into the project's normalized result format.

NOTICE: The primary processing pipeline no longer uses this module.
The new flow (ai_tasks.py) uses:
  1. QwenPaw returns structured JSON directly
  2. Backend validates with Pydantic schemas (report_schema.py)
  3. Backend renders Markdown via templates (report_renderer.py)

This module is retained ONLY for:
  - Processing historical data that used the old free-text output format.
  - Fallback/error-recovery when QwenPaw returns non-JSON output.
  - Testing backward compatibility.

New code should NOT import from this module.
"""
import json
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)


def parse_resume_screening_result(raw_result: dict | str) -> dict:
    """[DEPRECATED] Parse and normalize resume screening result.

    Use report_schema.ResumeScreeningResultV1 for new code.
    """
    """Parse and normalize resume screening result."""
    data = _coerce_result(raw_result)
    result = _normalize_fields(data)
    result["report_markdown"] = _clean_report_markdown(
        result.get("report_markdown") or _extract_report_from_text(str(raw_result))
    )
    return result


def parse_interview_evaluation_result(raw_result: dict | str) -> dict:
    """Parse and normalize interview evaluation result."""
    data = _coerce_result(raw_result)
    result = _normalize_fields(data)
    result["report_markdown"] = _clean_report_markdown(
        result.get("report_markdown") or _extract_report_from_text(str(raw_result))
    )
    return result


def _coerce_result(raw_result: dict | str) -> dict:
    if isinstance(raw_result, dict):
        return raw_result

    text = _strip_code_fence(str(raw_result))
    parsed = _loads_json_object(text)
    if parsed is not None:
        return parsed

    logger.warning("Failed to parse QwenPaw result as JSON; falling back to markdown extraction")
    return _extract_from_markdown(text)


def _normalize_fields(data: dict) -> dict:
    """Map various field naming conventions to standard fields."""
    field_mapping = {
        "classification": [
            "classification",
            "class",
            "\u7ed3\u8bba",
            "\u540d\u5355",
            "\u9ed1\u767d\u7070",
            "\u7b80\u5386\u7ed3\u8bba",
        ],
        "recommendation": [
            "recommendation",
            "recommend",
            "\u5efa\u8bae",
            "\u63a8\u8350\u610f\u89c1",
            "\u5f55\u7528\u5efa\u8bae",
        ],
        "total_score": [
            "total_score",
            "totalScore",
            "score",
            "\u7efc\u5408\u8bc4\u5206",
            "\u603b\u5206",
            "\u8bc4\u5206",
        ],
        "report_markdown": [
            "report_markdown",
            "report",
            "\u62a5\u544a",
            "report_text",
            "analysis",
            "\u5206\u6790\u62a5\u544a",
        ],
    }

    result: dict[str, Any] = {}
    for standard_key, possible_keys in field_mapping.items():
        for key in possible_keys:
            if key in data and data[key] not in (None, ""):
                result[standard_key] = data[key]
                break

    scores = data.get("scores") or data.get("\u8bc4\u5206\u9879") or []
    result["scores"] = scores if isinstance(scores, list) else []

    for list_key, aliases in {
        "highlights": ["highlights", "strengths", "\u4eae\u70b9", "\u4f18\u52bf"],
        "risk_points": ["risk_points", "risks", "weaknesses", "\u98ce\u9669\u70b9", "\u4e0d\u8db3"],
    }.items():
        for alias in aliases:
            value = data.get(alias)
            if value:
                result[list_key] = value if isinstance(value, list) else [str(value)]
                break

    return result


def _extract_from_markdown(text: str) -> dict:
    report = _clean_report_markdown(_extract_report_from_text(text))
    result: dict[str, Any] = {"report_markdown": report}

    classification_patterns = [
        r"(?:\u7ed3\u8bba|\u540d\u5355|\u5206\u7c7b|\u7b80\u5386\u7ed3\u8bba)[:\uff1a]\s*(\u9ed1\u540d\u5355|\u7070\u540d\u5355|\u767d\u540d\u5355)",
        r"(\u9ed1\u540d\u5355|\u7070\u540d\u5355|\u767d\u540d\u5355)",
    ]
    for pattern in classification_patterns:
        match = re.search(pattern, report)
        if match:
            result["classification"] = match.group(1)
            break

    recommendation_patterns = [
        r"(?:\u5efa\u8bae|\u63a8\u8350\u610f\u89c1|\u5f55\u7528\u5efa\u8bae)[:\uff1a]\s*([^\n\r#|]+)",
        r"(\u5f3a\u70c8\u63a8\u8350|\u63a8\u8350|\u5f85\u5b9a|\u4e0d\u63a8\u8350|\u5efa\u8bae\u901a\u8fc7|\u5efa\u8bae\u8fdb\u5165\u590d\u8bd5)",
    ]
    for pattern in recommendation_patterns:
        match = re.search(pattern, report)
        if match:
            result["recommendation"] = match.group(1).strip()
            break

    score_patterns = [
        r"(?:\u7efc\u5408\u8bc4\u5206|\u603b\u5206|\u8bc4\u5206)[:\uff1a]\s*(\d{1,3})",
        r"(\d{1,3})\s*\u5206",
    ]
    for pattern in score_patterns:
        match = re.search(pattern, report)
        if match:
            result["total_score"] = min(int(match.group(1)), 100)
            break

    return result


def _strip_code_fence(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json|markdown|md)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text).strip()
    return text


def _loads_json_object(text: str) -> dict | None:
    for candidate in _iter_json_candidates(text):
        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            return parsed
    return None


def _iter_json_candidates(text: str):
    stripped = _strip_code_fence(text)
    if stripped.startswith("{") and stripped.endswith("}"):
        yield stripped

    fence_matches = re.finditer(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", text, flags=re.IGNORECASE)
    for match in fence_matches:
        yield match.group(1)

    start_positions = [m.start() for m in re.finditer(r"\{", text)]
    for start in start_positions:
        depth = 0
        in_string = False
        escaped = False
        for idx in range(start, len(text)):
            ch = text[idx]
            if in_string:
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == '"':
                    in_string = False
                continue
            if ch == '"':
                in_string = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    yield text[start:idx + 1]
                    break


def _extract_report_from_text(text: str) -> str:
    text = _strip_code_fence(text)

    parsed = _loads_json_object(text)
    if parsed:
        value = _normalize_fields(parsed).get("report_markdown")
        if value:
            return str(value)

    markers = [
        "\u5206\u6790\u62a5\u544a",
        "\u7b80\u5386\u5206\u6790\u62a5\u544a",
        "\u9762\u8bd5\u8bc4\u4ef7\u62a5\u544a",
        "## ",
        "# ",
    ]
    positions = [text.find(marker) for marker in markers if text.find(marker) >= 0]
    if positions:
        return text[min(positions):]
    return text


def _clean_report_markdown(text: str) -> str:
    text = str(text or "").replace("\x00", "").strip()
    text = _strip_code_fence(text)

    # --- Step 1: Remove embedded SSE / plugin-call JSON artifacts ---
    # Lines that are JSON SSE events (sequence_number, plugin_call_output, read_file)
    text = re.sub(
        r"""(?is)\{[^{}]*"(?:sequence_number|call_id|plugin_call_output|plugin_call|read_file)"[^{}]*\}""",
        "",
        text,
    )
    # Lines that contain "type":"plugin_call_output" or "name":"read_file" (partial JSON)
    text = re.sub(
        r"""(?is)\{[^{}]*"type"\s*:\s*"plugin_call_output"[^{}]*\}""",
        "",
        text,
    )
    # Remove "data":{"call_id":"...","name":"read_file","output":[...]}
    text = re.sub(
        r"""(?is)"data"\s*:\s*\{[^}]*"read_file"[^}]*\}""",
        "",
        text,
    )
    text = re.sub(
        r"""(?is)"output"\s*:\s*\[.*?\]""",
        "",
        text,
    )

    # --- Step 2: Remove long sequences of binary / non-printable content ---
    # Strip lines where printable ratio is very low (PDF binary data, etc.)
    lines = text.splitlines()
    filtered_lines = []
    for line in lines:
        if not line.strip():
            continue
        printable = sum(1 for ch in line if ch.isprintable() or ch.isspace())
        if len(line) > 100 and printable / max(len(line), 1) < 0.7:
            continue  # heavy binary line
        filtered_lines.append(line)
    text = "\n".join(filtered_lines)

    # --- Step 3: Find the start of the actual report ---
    cut_pos = -1

    # Priority 1: ===REPORT_START=== marker (agent sometimes follows instructions)
    marker = "===REPORT_START==="
    pos = text.find(marker)
    if pos >= 0:
        after = text[pos + len(marker):].strip()
        if len(after) > 200:
            cut_pos = pos + len(marker)
            # also end on the marker if it appears a second time
            second_pos = text.find(marker, pos + 1)
            if second_pos >= 0:
                text = text[:second_pos]  # drop anything after second marker
    else:
        # Fallback: ===REPORT_START=== with = signs only
        pos = text.find("==REPORT_START==")
        if pos >= 0:
            cut_pos = pos + len("==REPORT_START==")

    # Priority 2: FIRST [\u8bc4\u5206: with actual number (not template {\u52a0\u6743\u603b\u5206})
    if cut_pos < 0:
        matches = list(re.finditer(r"\[\u8bc4\u5206\s*:\s*\d+", text))
        if matches:
            match_start = matches[0].start()
            cut_pos = text.rfind("\n", 0, match_start) + 1

    # Priority 3: FIRST \u3007\u3001\u7b80\u5386\u8bc4\u5206
    if cut_pos < 0:
        first_occurrence = text.find("\u3007\u3001\u7b80\u5386\u8bc4\u5206")
        if first_occurrence >= 0:
            cut_pos = text.rfind("\n", 0, first_occurrence) + 1

    if cut_pos > 0:
        candidate = text[cut_pos:].strip()
        if len(candidate) > 200:
            text = candidate

    # Priority 4: LAST occurrence of comprehensive analysis section markers
    # (handles sales/delivery agents that output extensive thinking before the report)
    if cut_pos <= 0:
        for marker in ["综合等级判定", "结论分析", "综合评定", "等级判定"]:
            pos = text.rfind(marker)
            if pos >= 0:
                line_start = text.rfind("\n", 0, pos)
                candidate_cut = (line_start + 1) if line_start >= 0 else pos
                candidate_text = text[candidate_cut:].strip()
                if len(candidate_text) > 500:
                    text = candidate_text
                    break

    # Priority 5: Look for the last transition from thinking-style to report-style.
    # Find the last line starting with a first-person/speculative pattern,
    # then take everything after it.
    if cut_pos <= 0:
        thought_end = -1
        for match in re.finditer(
            r"(?m)^(?:Looking at|Now I|Let me|I need to|I should|I will|"
            r"Wait(?:,|!) |Actually,|First,|Based on|According to|"
            r"Now let|So I need|But the|不过，先让我|Now let me|"
            r"等等，让我|Now I have a complete picture)",
            text,
        ):
            thought_end = match.end()
        if thought_end >= 0 and thought_end < len(text) * 0.85:
            candidate = text[thought_end:].strip()
            if len(candidate) > 500:
                text = candidate

    # After cutting, remove model reasoning text that appears before the report.
    # Reasoning lines often contain specific English meta-phrases or short planning notes.
    reasoning_cut = re.search(
        r"(?i)\n(Now (I|let)|Let me|Here (are|is) the|I need to|I should|I will|"
        r"Wait,|Actually,|First,|Next,|Based on|According to|So,|"
        r"[Tt]he (user|candidate|resume|file))\b",
        text,
    )
    if reasoning_cut and reasoning_cut.start() > len(text) * 0.3:
        # Only cut if the reasoning is in the first 70% of text (not near the end)
        pass  # Keep it, it's near the end, likely part of the report

    # --- Step 4: Remove known noise lines ---
    noise_lines = [
        r"^\s*(I need to|Let me|We need to|The user|I should|I will|Now I|Now let|First,|Based on|According to|Actually|Wait|Let me re-check|Since the|So I need|But the|Looking at|Now let me|So I will|Per the|After analysis).*$",
        r"^\s*(Note:|Important:|Next,|Now,|So,|Here is|Here are|This is|Here's).*$",
        # Chinese thinking / planning patterns
        r"^\s*(\u6211\u9700\u8981|\u73b0\u5728\u6211\u9700\u8981|\u8ba9\u6211|\u73b0\u5728\u8ba9\u6211|\u9996\u5148|\u63a5\u4e0b\u6765|\u601d\u8003|\u5206\u6790\u8fc7\u7a0b|\u7b49\u4e00\u4e0b|\u5b9e\u9645[\u4e0a]?|\u6839\u636e|\u6ce8\u610f|\u67e5\u770b|\u67e5\u8be2|\u597d\u7684\uff0c|\u597d\uff0c\u73b0\u5728|\u73b0\u5728\u6211\u770b|\u6211\u770b\u4e00\u4e0b|\u4e0d\u5982\u5148\u8ba9\u6211|\u4e0d\u8fc7\uff0c\u5148\u8ba9\u6211)[:\uff1a]?.*$",
        r"^\s*(## |### )?(Output|output|Thinking|\u601d\u8003|Reasoning|reasoning|Analysis|analysis|Plan|plan)\s*$",
        r"^\s*</?think>\s*$",
        r"^\s*```(?:json|markdown|md)?\s*$",
        r"^\s*```\s*$",
        r'^\s*",\s*"(classification|recommendation|total_score|report_markdown|scores|highlights|risk_points)".*$',
        r"^\s*[,}\]]+\s*$",
        # Post-report planning lines
        r"^\s*(But the|Per the rules|After analysis I|Let me do the|Now I have a complete picture).*$",
        # Lines that are just section titles repeated as planning notes
        r"^\s*[-*]\s*(\u5019\u9009\u4eba\u6982\u89c8|\u5c97\u4f4d\u5339\u914d\u5ea6|\u6838\u5fc3\u4f18\u52bf|\u98ce\u9669\u70b9|\u8bc4\u5206\u660e\u7ec6|\u9ed1\u767d\u7070\u540d\u5355|\u5f55\u7528|\u63a8\u8fdb).*$",
        # Lines that are just the candidate info being re-stated (thinking not report)
        r"^\s*\u59d3\u540d[\uff1a:]\s*\S+\s*\uff0c?\s*\u7535\u8bdd[\uff1a:]\s*\S+.*$",
        # Lines that start with step keywords (thinking, not report)
        r"^\s*\u7b2c\u4e00\u6b65[\uff1a:].*$",
        r"^\s*\u7b2c\u4e8c\u6b65[\uff1a:].*$",
        r"^\s*[-\u25cf\u25b6]\s*(\u767d\u540d\u5355|\u7070\u540d\u5355|\u9ed1\u540d\u5355).*\u2713.*$",
        # Lines that are just re-verification / self-check (thinking, not report)
        r"^\s*\u7b49\u7b49\uff0c[\u8ba9\u6211\u6211\u770b].*$",
        r"^\s*Wait,.*$",
    ]

    kept_lines: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            kept_lines.append("")
            continue
        if any(re.search(pattern, stripped, flags=re.IGNORECASE) for pattern in noise_lines):
            continue
        if _looks_like_binary_noise(stripped):
            continue
        kept_lines.append(line.rstrip())

    text = "\n".join(kept_lines).strip()
    text = re.sub(r"\n{3,}", "\n\n", text)

    # --- Step 5: Cut trailing post-report model reasoning ---
    # After the report, the agent often continues with more thinking.
    # Cut at the first indicator that the report has ended.
    post_report = re.search(
        r"(?i)(Now I have a complete picture|Now I have all the rules|"
        r"Let me compose|No record exists|Let me now proceed|"
        r"I'[lv]l note the|I should also|Now let me also|Let me also|"
        r"Per the rules)",
        text,
    )
    if post_report:
        before = text[:post_report.start()]
        if len(before.strip()) > 500:
            text = before.strip()

    # Also handle case where ===REPORT_START=== is found but agent continues after report.
    # If report has proper ending markers, cut after the last known section.
    end_markers = [
        r"(?i)(?:好，现在输出报告|好的，那我就按规则|Now let me compose|"
        r"好，我这就按规则|Now I will compose)",
    ]
    for pattern in end_markers:
        match = re.search(pattern, text)
        if match:
            before = text[:match.start()]
            if len(before.strip()) > 500:
                text = before.strip()
                break

    # --- Step 6: Remove trailing binary / low-printable tail ---
    lines = text.splitlines(keepends=True)
    if lines:
        # Check if the last 3+ lines or last ~300 chars are low-printable
        tail = "".join(lines[-5:])
        printable = sum(1 for ch in tail if ch.isprintable() or ch.isspace())
        if len(tail) > 50 and printable / len(tail) < 0.6:
            # Binary tail found — find last clean cutoff
            for i in range(len(lines) - 1, -1, -1):
                chunk = "".join(lines[i:])
                p = sum(1 for ch in chunk if ch.isprintable() or ch.isspace())
                if len(chunk) > 30 and p / len(chunk) < 0.6:
                    continue
                text = "".join(lines[:i + 1]).strip()
                break

    return text


def _extract_report_body(text: str, max_chars: int = 12000) -> str:
    """Extract the actual report body from QwenPaw output for extraction phase.

    The agent output often has thinking/reasoning before the report.
    This function finds the report portion and returns it for field extraction.
    """
    if not text or len(text) <= max_chars:
        return text

    # Strategy 1: Find standardized markers (last occurrence wins)
    markers = [
        "===REPORT_START===",
        "[评分:",
        "综合等级判定",
        "结论分析",
        "综合评定",
    ]
    for marker in markers:
        pos = text.rfind(marker)
        if pos >= 0:
            return text[pos:pos + max_chars]

    # Strategy 2: Take the last portion (report tends to be at the end)
    return text[-max_chars:]


def _looks_like_binary_noise(line: str) -> bool:
    if len(line) < 8:
        return False
    printable = sum(1 for ch in line if ch.isprintable() or ch.isspace())
    if printable / len(line) < 0.85:
        return True
    cjk = sum(1 for ch in line if "\u4e00" <= ch <= "\u9fff")
    ascii_alnum = sum(1 for ch in line if ch.isascii() and ch.isalnum())
    punctuation = sum(1 for ch in line if ch in "{}[]<>\\/|=_`~^")
    if cjk == 0 and punctuation + ascii_alnum > len(line) * 0.85 and len(line.split()) <= 3:
        return True
    return False
