"""AI task worker with structured QwenPaw report delivery.

QwenPaw can still do the analysis through its console chat endpoint, but the
frontend-facing report is produced by this backend from schema-validated JSON.
Raw QwenPaw output is stored on the task for diagnostics only.
"""

import json
import logging
import uuid

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.integrations.qwenpaw.agents import (
    normalize_position_type,
    resolve_display_agent_id,
    resolve_qwenpaw_agent_id,
)
from app.integrations.qwenpaw.client import QwenpawClient
from app.integrations.qwenpaw.report_renderer import render_interview_report, render_resume_report
from app.integrations.qwenpaw.report_schema import (
    ClassificationEnum,
    InterviewEvaluationResultV1,
    InterviewRecommendationEnum,
    RecommendationEnum,
    ResumeScreeningResultV1,
)
from app.models.evaluation_version import EvaluationVersion
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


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


def _build_console_payload(
    user_id: str,
    session_prefix: str,
    prompt: str,
    extra_content: list[dict] | None = None,
) -> dict:
    content = [{"type": "text", "text": prompt}]
    if extra_content:
        content.extend(extra_content)

    return {
        "channel": "console",
        "user_id": user_id,
        "session_id": f"{session_prefix}-{uuid.uuid4().hex}",
        "input": [{"content": content}],
    }


def _qwenpaw_client() -> QwenpawClient:
    return QwenpawClient(
        base_url=settings.qwenpaw_base_url,
        timeout_seconds=settings.qwenpaw_timeout_seconds,
        api_key=settings.qwenpaw_api_key,
    )


def _call_qwenpaw_agent(agent_id: str, payload: dict) -> dict:
    return _qwenpaw_client().console_chat(agent_id=agent_id, payload=payload)


def _upload_qwenpaw_file(agent_id: str, file_path: str, filename: str) -> dict:
    return _qwenpaw_client().upload_file(agent_id=agent_id, file_path=file_path, filename=filename)


def _extract_json(text: str) -> dict | None:
    """Extract the best JSON object from raw model response text."""
    clean = (text or "").strip()
    if not clean:
        return None

    try:
        parsed = json.loads(clean)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        pass

    from app.integrations.qwenpaw.result_parser import _iter_json_candidates, _strip_code_fence

    valid: list[dict] = []
    for candidate in _iter_json_candidates(_strip_code_fence(clean)):
        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            valid.append(parsed)

    if not valid:
        return None

    for candidate in reversed(valid):
        if candidate.get("schema_version"):
            return candidate

    for candidate in reversed(valid):
        if (
            candidate.get("classification")
            or candidate.get("recommendation")
            or candidate.get("total_score") is not None
        ):
            return candidate

    return valid[-1]


def _validate_and_render_resume(raw_json: dict) -> tuple[dict, str] | None:
    try:
        validated = ResumeScreeningResultV1(**raw_json)
        data = validated.model_dump(mode="json")
        return data, render_resume_report(data)
    except Exception as exc:
        logger.warning("Resume JSON validation failed: %s", exc)
        return None


def _validate_and_render_interview(raw_json: dict) -> tuple[dict, str] | None:
    try:
        validated = InterviewEvaluationResultV1(**raw_json)
        data = validated.model_dump(mode="json")
        return data, render_interview_report(data)
    except Exception as exc:
        logger.warning("Interview JSON validation failed: %s", exc)
        return None


def _normalize_resume_business_values(parsed: dict) -> dict:
    cls_value = str(parsed.get("classification", "")).strip().lower()
    rec_value = str(parsed.get("recommendation", "")).strip().lower()

    try:
        ClassificationEnum(cls_value)
        parsed["classification"] = _CLASSIFICATION_MAP.get(cls_value, cls_value)
    except ValueError:
        pass

    try:
        RecommendationEnum(rec_value)
        parsed["recommendation"] = _RESUME_RECOMMENDATION_MAP.get(rec_value, rec_value)
    except ValueError:
        pass

    return parsed


def _normalize_interview_business_values(parsed: dict) -> dict:
    rec_value = str(parsed.get("recommendation", "")).strip().lower()

    try:
        InterviewRecommendationEnum(rec_value)
        parsed["recommendation"] = _INTERVIEW_RECOMMENDATION_MAP.get(rec_value, rec_value)
    except ValueError:
        pass

    return parsed


_RESUME_JSON_SCHEMA = """{
  "schema_version": "resume_screening.v1",
  "candidate_summary": "2-4 sentence summary of the candidate's background and overall assessment",
  "classification": "whitelist | graylist | blacklist",
  "recommendation": "strong_recommend | recommend | pending | not_recommend",
  "total_score": 0,
  "position_match": { "score": 0, "comment": "assessment of position fit" },
  "scores": [
    { "name": "dimension name", "score": 0, "max_score": 100, "comment": "comment" }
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

Read the attached resume and produce ONLY one valid JSON object as your final response.
Do not include markdown, explanations, thinking, code fences, or any text before or after the JSON.

Candidate:
- name: {candidate.get("name", "")}
- phone: {candidate.get("phone", "")}
- email: {candidate.get("email", "")}

JSON schema:
{_RESUME_JSON_SCHEMA}

Rules:
- schema_version must be "resume_screening.v1".
- classification must be one of: "whitelist", "graylist", "blacklist".
- recommendation must be one of: "strong_recommend", "recommend", "pending", "not_recommend".
- evidence.type must be "resume".
- total_score and every score must be integers from 0 to 100.
- Quote only resume evidence that is actually present in the attached file.
""".strip()


_INTERVIEW_JSON_SCHEMA = """{
  "schema_version": "interview_evaluation.v1",
  "candidate_summary": "2-4 sentence summary of interview performance and overall assessment",
  "recommendation": "pass | next_round | pending | not_recommend",
  "total_score": 0,
  "scores": [
    { "name": "dimension name", "score": 0, "max_score": 100, "comment": "comment" }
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

Evaluate this {round_type} round interview and produce ONLY one valid JSON object as your final response.
Do not include markdown, explanations, thinking, code fences, or any text before or after the JSON.

Candidate:
- name: {candidate.get("name", "")}
- phone: {candidate.get("phone", "")}
- email: {candidate.get("email", "")}

Previous resume assessment:
{resume_report[:2000]}

Interview transcript:
{transcript_text[:10000]}

JSON schema:
{_INTERVIEW_JSON_SCHEMA}

Rules:
- schema_version must be "interview_evaluation.v1".
- recommendation must be one of: "pass", "next_round", "pending", "not_recommend".
- evidence.type must be "interview".
- total_score and every score must be integers from 0 to 100.
- Quote only statements that are actually present in the interview transcript.
""".strip()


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


@celery_app.task(bind=True, max_retries=3, default_retry_delay=30)
def process_ai_task(self, task_id: int):
    """Execute an AI task through QwenPaw and store validated report artifacts."""
    engine = create_engine(settings.database_url.replace("+psycopg", "+psycopg2").replace("+asyncpg", "+psycopg2"))

    with Session(engine) as db:
        from app.models.ai_task import AiTask
        from app.models.candidate import Candidate
        from app.models.file_asset import FileAsset
        from app.models.interview import Interview
        from app.models.resume import Resume

        task = db.execute(select(AiTask).where(AiTask.id == task_id)).scalar_one_or_none()
        if not task:
            logger.error("Task %s not found", task_id)
            return

        try:
            task.status = "running"
            db.commit()

            candidate = db.execute(select(Candidate).where(Candidate.id == task.candidate_id)).scalar_one()
            candidate_dict = {
                "name": candidate.name,
                "phone": candidate.phone,
                "email": candidate.email,
            }

            if task.task_type == "resume_screening":
                _process_resume_screening(db, task, candidate, candidate_dict, Resume, FileAsset)
            elif task.task_type == "interview_evaluation":
                _process_interview_evaluation(db, task, candidate, candidate_dict, Resume, Interview)
            else:
                raise ValueError(f"Unsupported AI task type: {task.task_type}")

            task.status = "success"
            db.commit()
            logger.info("Task %s completed successfully", task_id)

        except Exception as exc:
            logger.error("Task %s failed: %s", task_id, str(exc))
            task.status = "failed"
            task.error_message = str(exc)
            db.commit()
            return


def _process_resume_screening(db: Session, task, candidate, candidate_dict: dict, Resume, FileAsset) -> None:
    resume = db.execute(select(Resume).where(Resume.id == task.target_id)).scalar_one()

    position_type = normalize_position_type(task.position_type or resume.position_type or candidate.position_type)
    agent_id = resolve_qwenpaw_agent_id(position_type)
    display_agent_id = resolve_display_agent_id(position_type)

    if not resume.file_asset_id:
        raise ValueError("Resume has no original file attachment; cannot send file to QwenPaw")

    asset = db.execute(select(FileAsset).where(FileAsset.id == resume.file_asset_id)).scalar_one_or_none()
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
    report_payload = _build_console_payload(
        user_id=f"candidate-{candidate.id}",
        session_prefix=f"resume-{resume.id}",
        prompt=_resume_report_prompt(position_type, candidate_dict),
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
    task.response_payload_json = json.dumps({"report_response": report_response}, ensure_ascii=False)
    db.commit()

    raw_json = _extract_json(response_text)
    validated_and_rendered = _validate_and_render_resume(raw_json) if raw_json else None
    if not validated_and_rendered:
        raise ValueError("QwenPaw resume output did not match resume_screening.v1 JSON schema")

    validated_json, rendered_markdown = validated_and_rendered
    validated_json["report_markdown"] = rendered_markdown
    task.normalized_result_json = json.dumps(validated_json, ensure_ascii=False)

    db_values = _normalize_resume_business_values(dict(validated_json))
    resume.position_type = position_type
    resume.skill_name = display_agent_id
    resume.model_version = "qwenpaw-screening-v2"
    resume.classification = db_values.get("classification", resume.classification)
    resume.recommendation = db_values.get("recommendation", resume.recommendation)
    resume.total_score = validated_json.get("total_score", resume.total_score)
    resume.ai_result_json = task.normalized_result_json
    resume.ai_report_markdown = rendered_markdown
    candidate.status = "resume_screened"

    _create_evaluation_version(
        db=db,
        candidate_id=candidate.id,
        target_type="resume",
        target_id=resume.id,
        source="ai",
        result_json=task.normalized_result_json,
        report_markdown=rendered_markdown,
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


def _process_interview_evaluation(db: Session, task, candidate, candidate_dict: dict, Resume, Interview) -> None:
    interview = db.execute(select(Interview).where(Interview.id == task.target_id)).scalar_one()

    latest_resume = (
        db.execute(
            select(Resume)
            .where(Resume.candidate_id == task.candidate_id)
            .order_by(Resume.created_at.desc())
        )
        .scalars()
        .first()
    )
    resume_report = latest_resume.ai_report_markdown if latest_resume else ""
    position_type = normalize_position_type(
        task.position_type
        or (latest_resume.position_type if latest_resume else "")
        or candidate.position_type
    )
    agent_id = resolve_qwenpaw_agent_id(position_type)
    display_agent_id = resolve_display_agent_id(position_type)
    round_type = task.round_type or interview.round_type or "first"

    report_payload = _build_console_payload(
        user_id=f"candidate-{candidate.id}",
        session_prefix=f"interview-{interview.id}",
        prompt=_interview_report_prompt(
            position_type=position_type,
            round_type=round_type,
            candidate=candidate_dict,
            resume_report=resume_report,
            transcript_text=interview.transcript_text,
        ),
    )

    task.position_type = position_type
    task.request_payload_json = json.dumps(
        {
            "agent_id": display_agent_id,
            "qwenpaw_agent_id": agent_id,
            "report_payload": report_payload,
        },
        ensure_ascii=False,
    )
    db.commit()

    report_response = _call_qwenpaw_agent(agent_id, report_payload)
    response_text = report_response.get("text", "")
    task.response_payload_json = json.dumps({"report_response": report_response}, ensure_ascii=False)
    db.commit()

    raw_json = _extract_json(response_text)
    validated_and_rendered = _validate_and_render_interview(raw_json) if raw_json else None
    if not validated_and_rendered:
        raise ValueError("QwenPaw interview output did not match interview_evaluation.v1 JSON schema")

    validated_json, rendered_markdown = validated_and_rendered
    validated_json["report_markdown"] = rendered_markdown
    task.normalized_result_json = json.dumps(validated_json, ensure_ascii=False)

    db_values = _normalize_interview_business_values(dict(validated_json))
    interview.recommendation = db_values.get("recommendation", interview.recommendation)
    interview.total_score = validated_json.get("total_score", interview.total_score)
    interview.ai_result_json = task.normalized_result_json
    interview.ai_report_markdown = rendered_markdown
    interview.status = "completed"

    _create_evaluation_version(
        db=db,
        candidate_id=candidate.id,
        target_type="interview",
        target_id=interview.id,
        source="ai",
        result_json=task.normalized_result_json,
        report_markdown=rendered_markdown,
        input_snapshot_json=json.dumps(
            {
                "agent_id": display_agent_id,
                "qwenpaw_agent_id": agent_id,
                "report_payload": report_payload,
            },
            ensure_ascii=False,
        ),
    )
