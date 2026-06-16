"""AI task worker — hybrid two-stage flow with structured validation and template rendering.

Following the structured delivery plan:
  1. QwenPaw generates analysis (follows its SKILL.md, as before)
  2. Backend extracts structured JSON from the analysis (second stage)
  3. Backend validates JSON against strict Pydantic schemas
  4. Backend renders deterministic Markdown via templates (PRIMARY)
  5. Falls back to cleaned QwenPaw markdown if validation fails

Data flow:
  Stage 1 (report) → QwenPaw → free-text markdown (follows SKILL.md)
  Stage 2 (extract) → QwenPaw → structured JSON
  Validation → Pydantic schema
  Primary storage → template-rendered Markdown + validated JSON
  Fallback storage → cleaned QwenPaw Markdown (if validation fails)
"""

import json
import logging
import re
import uuid

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.integrations.qwenpaw.agents import normalize_position_type, resolve_display_agent_id, resolve_qwenpaw_agent_id
from app.integrations.qwenpaw.client import QwenpawClient
from app.integrations.qwenpaw.report_renderer import render_interview_report, render_resume_report
from app.integrations.qwenpaw.report_schema import (
    ClassificationEnum,
    InterviewRecommendationEnum,
    RecommendationEnum,
)
from app.models.evaluation_version import EvaluationVersion
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────
#  Display maps (English → Chinese for DB columns)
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


# ──────────────────────────────────────────────
#  Core helpers
# ──────────────────────────────────────────────


def _build_console_payload(user_id: str, session_prefix: str, prompt: str, extra_content: list[dict] | None = None) -> dict:
    content = [
        {
            "type": "text",
            "text": prompt,
        }
    ]
    if extra_content:
        content.extend(extra_content)

    return {
        "channel": "console",
        "user_id": user_id,
        "session_id": f"{session_prefix}-{uuid.uuid4().hex}",
        "input": [
            {
                "content": content
            }
        ],
    }


def _call_qwenpaw_agent(agent_id: str, payload: dict) -> dict:
    client = QwenpawClient(
        base_url=settings.qwenpaw_base_url,
        timeout_seconds=settings.qwenpaw_timeout_seconds,
        api_key=settings.qwenpaw_api_key,
    )
    return client.console_chat(agent_id=agent_id, payload=payload)


def _upload_qwenpaw_file(agent_id: str, file_path: str, filename: str) -> dict:
    client = QwenpawClient(
        base_url=settings.qwenpaw_base_url,
        timeout_seconds=settings.qwenpaw_timeout_seconds,
        api_key=settings.qwenpaw_api_key,
    )
    return client.upload_file(agent_id=agent_id, file_path=file_path, filename=filename)


# ──────────────────────────────────────────────
#  JSON extraction from text
# ──────────────────────────────────────────────


def _extract_json(text: str) -> dict | None:
    """Extract the best JSON object from raw model response text.

    Strategy:
      1. Direct json.loads() for clean JSON.
      2. Strip code fences and find ALL JSON candidates.
      3. Prefer the LAST candidate with 'schema_version' (structured output).
      4. Fall back to the last valid JSON.
      5. Fall back to any valid JSON.
    """
    clean = text.strip()
    if not clean:
        return None

    # Direct parse
    try:
        return json.loads(clean)
    except json.JSONDecodeError:
        pass

    # Find all JSON candidates
    from app.integrations.qwenpaw.result_parser import _iter_json_candidates, _strip_code_fence

    stripped = _strip_code_fence(clean)
    all_candidates = list(_iter_json_candidates(stripped))

    valid: list[dict] = []
    for candidate_str in all_candidates:
        try:
            parsed = json.loads(candidate_str)
            if isinstance(parsed, dict):
                valid.append(parsed)
        except json.JSONDecodeError:
            continue

    if not valid:
        return None

    # Priority 1: last candidate with schema_version
    for cand in reversed(valid):
        if cand.get("schema_version"):
            return cand

    # Priority 2: any candidate with classification/recommendation/total_score
    for cand in reversed(valid):
        if cand.get("classification") or cand.get("recommendation") or cand.get("total_score") is not None:
            return cand

    # Priority 3: last valid candidate
    return valid[-1]


# ──────────────────────────────────────────────
#  JSON validation
# ──────────────────────────────────────────────


def _validate_and_render_resume(raw_json: dict) -> tuple[dict, str] | None:
    """Validate raw JSON against ResumeScreeningResultV1 schema and render markdown.

    Returns (validated_dict, markdown) on success, None on failure.
    """
    from app.integrations.qwenpaw.report_schema import ResumeScreeningResultV1

    try:
        validated = ResumeScreeningResultV1(**raw_json)
        vd = validated.model_dump()
        md = render_resume_report(vd)
        return (vd, md)
    except Exception as e:
        logger.warning("Resume JSON validation failed: %s", e)
        return None


def _validate_and_render_interview(raw_json: dict) -> tuple[dict, str] | None:
    """Validate raw JSON against InterviewEvaluationResultV1 schema and render markdown."""
    from app.integrations.qwenpaw.report_schema import InterviewEvaluationResultV1

    try:
        validated = InterviewEvaluationResultV1(**raw_json)
        vd = validated.model_dump()
        md = render_interview_report(vd)
        return (vd, md)
    except Exception as e:
        logger.warning("Interview JSON validation failed: %s", e)
        return None


# ──────────────────────────────────────────────
#  Value normalization for DB columns
# ──────────────────────────────────────────────


def _normalize_resume_business_values(parsed: dict) -> dict:
    """Convert English enum values to Chinese for DB storage."""
    cls_val = str(parsed.get("classification", "")).strip().lower()
    rec_val = str(parsed.get("recommendation", "")).strip().lower()

    try:
        ClassificationEnum(cls_val)
        parsed["classification"] = _CLASSIFICATION_MAP.get(cls_val, cls_val)
    except ValueError:
        pass

    try:
        RecommendationEnum(rec_val)
        parsed["recommendation"] = _RESUME_RECOMMENDATION_MAP.get(rec_val, rec_val)
    except ValueError:
        pass

    return parsed


def _normalize_interview_business_values(parsed: dict) -> dict:
    """Convert English interview recommendation to Chinese for DB storage."""
    rec_val = str(parsed.get("recommendation", "")).strip().lower()

    try:
        InterviewRecommendationEnum(rec_val)
        parsed["recommendation"] = _INTERVIEW_RECOMMENDATION_MAP.get(rec_val, rec_val)
    except ValueError:
        pass

    return parsed


# ──────────────────────────────────────────────
#  Prompts — Single stage: analyze per SKILL.md, then output JSON
# ──────────────────────────────────────────────


_RESUME_JSON_SCHEMA = """{
  "schema_version": "resume_screening.v1",
  "candidate_summary": "2-4 sentence summary of the candidate's background and overall assessment",
  "classification": "whitelist | graylist | blacklist",
  "recommendation": "strong_recommend | recommend | pending | not_recommend",
  "total_score": 0-100,
  "position_match": { "score": 0-100, "comment": "assessment of position fit" },
  "scores": [
    { "name": "dimension name", "score": 0-100, "max_score": 100, "comment": "comment" }
  ],
  "highlights": ["strength 1", "strength 2"],
  "risk_points": ["concern 1", "concern 2"],
  "interview_focus": ["question or area to probe"],
  "evidence": [
    { "type": "resume", "quote": "direct quote", "reason": "why this supports" }
  ]
}"""


def _resume_report_prompt(position_type: str, candidate: dict) -> str:
    return f"""You are a professional recruitment analyst for the {position_type} position.

You have TWO tasks to complete in this single response:

Task 1 — Follow your normal analysis process (your SKILL.md) to thoroughly analyze the attached resume. Complete ALL steps your SKILL.md requires, including any report output and archiving.

Task 2 — After EVERYTHING in Task 1 is done, at the VERY END of your response, output a JSON object with the structured results. Do this as the final step, after all other output.

JSON schema for Task 2:
{_RESUME_JSON_SCHEMA}

Supported enums:
- classification: "whitelist" | "graylist" | "blacklist"
- recommendation: "strong_recommend" | "recommend" | "pending" | "not_recommend"
- evidence.type: "resume"

IMPORTANT: Complete ALL of Task 1 (per SKILL.md) first. Then append the JSON at the end.""".strip()


_INTERVIEW_JSON_SCHEMA = """{
  "schema_version": "interview_evaluation.v1",
  "candidate_summary": "2-4 sentence summary of interview performance and overall assessment",
  "recommendation": "pass | next_round | pending | not_recommend",
  "total_score": 0-100,
  "scores": [
    { "name": "dimension name", "score": 0-100, "max_score": 100, "comment": "comment" }
  ],
  "highlights": ["strength 1", "strength 2"],
  "risk_points": ["concern 1", "concern 2"],
  "interview_focus": ["follow-up area for next round"],
  "evidence": [
    { "type": "interview", "quote": "candidate statement", "reason": "why this supports" }
  ]
}"""


def _interview_report_prompt(
    position_type: str,
    round_type: str,
    candidate: dict,
    resume_report: str,
    transcript_text: str,
) -> str:
    return f"""You are a professional interview evaluator for the {position_type} position.

You have TWO tasks to complete in this single response:

Task 1 — Follow your normal evaluation process (your SKILL.md) to thoroughly evaluate this {round_type} round interview. Complete ALL steps your SKILL.md requires, including any report output and archiving.

Previous resume assessment:
{resume_report[:2000]}

Interview transcript:
{transcript_text[:10000]}

Task 2 — After EVERYTHING in Task 1 is complete, at the VERY END of your response, output a JSON object with the structured results. Do this as the final step, after all other output.

JSON schema for Task 2:
{_INTERVIEW_JSON_SCHEMA}

Supported enums:
- recommendation: "pass" | "next_round" | "pending" | "not_recommend"
- evidence.type: "interview"

IMPORTANT: Complete ALL of Task 1 (per SKILL.md) first. Then append the JSON at the end.""".strip()


# ──────────────────────────────────────────────
#  Quality checks
# ──────────────────────────────────────────────


def _usable_report(text: str) -> bool:
    clean = (text or "").strip()
    if not clean or clean in {"{}", "[]", "null"}:
        return False
    return len(clean) >= 30


# ──────────────────────────────────────────────
#  Evaluation versioning
# ──────────────────────────────────────────────


def _create_evaluation_version(
    db: Session,
    candidate_id: int,
    target_type: str,
    target_id: int,
    source: str,
    result_json: str,
    report_markdown: str,
    change_reason: str = "",
    created_by: int | None = None,
    input_snapshot_json: str = "",
) -> EvaluationVersion:
    result = db.execute(
        select(func.coalesce(func.max(EvaluationVersion.version_no), 0)).where(
            EvaluationVersion.candidate_id == candidate_id,
            EvaluationVersion.target_type == target_type,
            EvaluationVersion.target_id == target_id,
        )
    )
    max_version = result.scalar() or 0

    version = EvaluationVersion(
        candidate_id=candidate_id,
        target_type=target_type,
        target_id=target_id,
        version_no=max_version + 1,
        source=source,
        input_snapshot_json=input_snapshot_json,
        result_json=result_json,
        report_markdown=report_markdown,
        change_reason=change_reason,
        created_by=created_by,
    )
    db.add(version)
    db.commit()
    db.refresh(version)
    return version


# ──────────────────────────────────────────────
#  Main task processor
# ──────────────────────────────────────────────


@celery_app.task(bind=True, max_retries=3, default_retry_delay=30)
def process_ai_task(self, task_id: int):
    """Execute an AI task: two-stage QwenPaw → JSON validation → Markdown rendering.

    Stage 1: QwenPaw generates free-text analysis (follows its SKILL.md).
    Stage 2: QwenPaw extracts structured JSON from the analysis.
    Backend: Validates JSON with Pydantic, renders deterministic Markdown.
    Fallback: If validation fails, uses cleaned QwenPaw markdown.
    """
    engine = create_engine(settings.database_url.replace("+psycopg", "+psycopg2").replace("+asyncpg", "+psycopg2"))

    with Session(engine) as db:
        from app.integrations.qwenpaw.result_parser import (
            _clean_report_markdown,
            parse_interview_evaluation_result,
            parse_resume_screening_result,
        )
        from app.models.ai_task import AiTask
        from app.models.candidate import Candidate
        from app.models.file_asset import FileAsset
        from app.models.interview import Interview
        from app.models.resume import Resume

        result = db.execute(select(AiTask).where(AiTask.id == task_id))
        task = result.scalar_one_or_none()
        if not task:
            logger.error("Task %s not found", task_id)
            return

        try:
            task.status = "running"
            db.commit()

            candidate_result = db.execute(select(Candidate).where(Candidate.id == task.candidate_id))
            candidate = candidate_result.scalar_one()
            candidate_dict = {
                "name": candidate.name,
                "phone": candidate.phone,
                "email": candidate.email,
            }

            # ── Resume Screening ──────────────────────────────────
            if task.task_type == "resume_screening":
                resume_result = db.execute(select(Resume).where(Resume.id == task.target_id))
                resume = resume_result.scalar_one()

                position_type = normalize_position_type(
                    task.position_type or resume.position_type or candidate.position_type
                )
                agent_id = resolve_qwenpaw_agent_id(position_type)
                display_agent_id = resolve_display_agent_id(position_type)
                if not resume.file_asset_id:
                    raise ValueError("Resume has no original file attachment; cannot send file to QwenPaw")

                asset_result = db.execute(select(FileAsset).where(FileAsset.id == resume.file_asset_id))
                asset = asset_result.scalar_one_or_none()
                if not asset:
                    raise ValueError("Resume original file asset not found; cannot send file to QwenPaw")

                uploaded_file = _upload_qwenpaw_file(agent_id, asset.storage_path, asset.original_name)
                file_url = uploaded_file.get("url", "")
                if not file_url:
                    raise ValueError("QwenPaw file upload did not return a file url")

                file_part = {
                    "type": "file",
                    "file_url": file_url,
                    "filename": uploaded_file.get("file_name") or asset.original_name,
                }

                # ── Single stage: analyze per SKILL.md then output JSON ──
                report_prompt = _resume_report_prompt(position_type, candidate_dict)
                report_payload = _build_console_payload(
                    user_id=f"candidate-{candidate.id}",
                    session_prefix=f"resume-{resume.id}",
                    prompt=report_prompt,
                    extra_content=[file_part],
                )

                task.position_type = position_type
                task.request_payload_json = json.dumps(
                    {
                        "agent_id": display_agent_id,
                        "qwenpaw_agent_id": agent_id,
                        "uploaded_file": uploaded_file,
                        "report_payload": report_payload,
                    },
                    ensure_ascii=False,
                )
                db.commit()

                report_response = _call_qwenpaw_agent(agent_id, report_payload)
                response_text = report_response.get("text", "")

                task.response_payload_json = json.dumps(
                    {"report_response": report_response},
                    ensure_ascii=False,
                )
                db.commit()

                # Try to extract & validate JSON from the response
                raw_json = _extract_json(response_text)
                validated_and_rendered = _validate_and_render_resume(raw_json) if raw_json else None

                if validated_and_rendered:
                    # PRIMARY: schema-validated JSON → template-rendered markdown
                    validated_json, rendered_md = validated_and_rendered

                    validated_json["report_markdown"] = rendered_md
                    task.normalized_result_json = json.dumps(validated_json, ensure_ascii=False)

                    db_values = _normalize_resume_business_values(dict(validated_json))

                    resume.position_type = position_type
                    resume.skill_name = display_agent_id
                    resume.model_version = "qwenpaw-screening-v2"
                    resume.classification = db_values.get("classification", resume.classification)
                    resume.recommendation = db_values.get("recommendation", resume.recommendation)
                    score_val = validated_json.get("total_score")
                    resume.total_score = score_val if score_val is not None else resume.total_score
                    resume.ai_result_json = task.normalized_result_json
                    resume.ai_report_markdown = rendered_md
                    candidate.status = "resume_screened"

                    report_md = rendered_md
                    logger.info("Task %s: template-rendered markdown (v2 schema)", task_id)

                else:
                    # FALLBACK: clean QwenPaw markdown + old parser
                    logger.warning("Task %s: schema validation failed, using fallback parser", task_id)

                    cleaned_report = _clean_report_markdown(response_text)
                    if not _usable_report(cleaned_report):
                        raise ValueError("QwenPaw returned an empty resume analysis report (fallback)")

                    old_parsed = parse_resume_screening_result(response_text)
                    old_parsed = _normalize_resume_business_values(old_parsed)
                    old_parsed["report_markdown"] = cleaned_report
                    task.normalized_result_json = json.dumps(old_parsed, ensure_ascii=False)

                    resume.position_type = position_type
                    resume.skill_name = display_agent_id
                    resume.model_version = "qwenpaw-console-chat"
                    resume.classification = old_parsed.get("classification", resume.classification)
                    resume.recommendation = old_parsed.get("recommendation", resume.recommendation)
                    score_val = old_parsed.get("total_score")
                    resume.total_score = score_val if score_val is not None else resume.total_score
                    resume.ai_result_json = task.normalized_result_json
                    resume.ai_report_markdown = cleaned_report
                    candidate.status = "resume_screened"

                    report_md = cleaned_report
                    logger.info("Task %s: using fallback cleaned markdown", task_id)

                _create_evaluation_version(
                    db=db,
                    candidate_id=candidate.id,
                    target_type="resume",
                    target_id=resume.id,
                    source="ai",
                    result_json=task.normalized_result_json,
                    report_markdown=report_md,
                    input_snapshot_json=json.dumps(
                        {
                            "agent_id": display_agent_id,
                            "qwenpaw_agent_id": agent_id,
                            "uploaded_file": uploaded_file,
                            "report_payload": report_payload,
                        },
                        ensure_ascii=False,
                    ),
                )

            # ── Interview Evaluation ──────────────────────────────
            elif task.task_type == "interview_evaluation":
                interview_result = db.execute(select(Interview).where(Interview.id == task.target_id))
                interview = interview_result.scalar_one()

                resume_result = db.execute(
                    select(Resume)
                    .where(Resume.candidate_id == task.candidate_id)
                    .order_by(Resume.created_at.desc())
                )
                latest_resume = resume_result.scalars().first()
                resume_report = latest_resume.ai_report_markdown if latest_resume else ""

                position_type = normalize_position_type(
                    task.position_type
                    or (latest_resume.position_type if latest_resume else "")
                    or candidate.position_type
                )
                agent_id = resolve_qwenpaw_agent_id(position_type)
                display_agent_id = resolve_display_agent_id(position_type)
                round_type = task.round_type or interview.round_type or "first"

                # ── Single stage: evaluate per SKILL.md then output JSON ──
                report_prompt = _interview_report_prompt(
                    position_type=position_type,
                    round_type=round_type,
                    candidate=candidate_dict,
                    resume_report=resume_report,
                    transcript_text=interview.transcript_text,
                )
                report_payload = _build_console_payload(
                    user_id=f"candidate-{candidate.id}",
                    session_prefix=f"interview-{interview.id}",
                    prompt=report_prompt,
                )

                task.position_type = position_type
                task.request_payload_json = json.dumps(
                    {"agent_id": display_agent_id, "qwenpaw_agent_id": agent_id, "report_payload": report_payload},
                    ensure_ascii=False,
                )
                db.commit()

                report_response = _call_qwenpaw_agent(agent_id, report_payload)
                response_text = report_response.get("text", "")

                task.response_payload_json = json.dumps(
                    {"report_response": report_response},
                    ensure_ascii=False,
                )
                db.commit()

                # Try to extract & validate JSON from the response
                raw_json = _extract_json(response_text)
                validated_and_rendered = _validate_and_render_interview(raw_json) if raw_json else None

                if validated_and_rendered:
                    validated_json, rendered_md = validated_and_rendered

                    validated_json["report_markdown"] = rendered_md
                    task.normalized_result_json = json.dumps(validated_json, ensure_ascii=False)

                    db_values = _normalize_interview_business_values(dict(validated_json))

                    interview.recommendation = db_values.get("recommendation", interview.recommendation)
                    score_val = validated_json.get("total_score")
                    interview.total_score = score_val if score_val is not None else interview.total_score
                    interview.ai_result_json = task.normalized_result_json
                    interview.ai_report_markdown = rendered_md
                    interview.status = "completed"

                    report_md = rendered_md
                    logger.info("Task %s: template-rendered interview md (v2 schema)", task_id)

                else:
                    logger.warning("Task %s: interview schema validation failed, using fallback parser", task_id)

                    cleaned_report = _clean_report_markdown(response_text)
                    if not _usable_report(cleaned_report):
                        raise ValueError("QwenPaw returned an empty interview evaluation report (fallback)")

                    old_parsed = parse_interview_evaluation_result(response_text)
                    old_parsed = _normalize_interview_business_values(old_parsed)
                    old_parsed["report_markdown"] = cleaned_report
                    task.normalized_result_json = json.dumps(old_parsed, ensure_ascii=False)

                    interview.recommendation = old_parsed.get("recommendation", interview.recommendation)
                    score_val = old_parsed.get("total_score")
                    interview.total_score = score_val if score_val is not None else interview.total_score
                    interview.ai_result_json = task.normalized_result_json
                    interview.ai_report_markdown = cleaned_report
                    interview.status = "completed"

                    report_md = cleaned_report
                    logger.info("Task %s: using fallback interview cleaned md", task_id)

                _create_evaluation_version(
                    db=db,
                    candidate_id=candidate.id,
                    target_type="interview",
                    target_id=interview.id,
                    source="ai",
                    result_json=task.normalized_result_json,
                    report_markdown=report_md,
                    input_snapshot_json=json.dumps(
                        {
                            "agent_id": display_agent_id,
                            "qwenpaw_agent_id": agent_id,
                            "report_payload": report_payload,
                        },
                        ensure_ascii=False,
                    ),
                )

            task.status = "success"
            db.commit()
            logger.info("Task %s completed successfully", task_id)

        except Exception as e:
            logger.error("Task %s failed: %s", task_id, str(e))
            task.status = "failed"
            task.error_message = str(e)
            db.commit()
            return
