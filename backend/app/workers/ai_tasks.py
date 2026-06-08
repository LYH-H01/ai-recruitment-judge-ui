import json
import logging
from celery import states
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from app.workers.celery_app import celery_app
from app.core.config import settings

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=30)
def process_ai_task(self, task_id: int):
    """Execute an AI task by calling qwenpaw service."""
    engine = create_engine(settings.database_url.replace("+psycopg", "+psycopg2").replace("+asyncpg", "+psycopg2"))

    with Session(engine) as db:
        from app.models.ai_task import AiTask
        from app.models.candidate import Candidate
        from app.models.resume import Resume
        from app.models.interview import Interview
        from app.integrations.qwenpaw.client import QwenpawClient
        from app.integrations.qwenpaw.payload_builder import (
            build_resume_screening_payload,
            build_interview_evaluation_payload,
        )
        from app.integrations.qwenpaw.result_parser import (
            parse_resume_screening_result,
            parse_interview_evaluation_result,
        )
        from app.services.evaluation_service import create_version

        result = db.execute(select(AiTask).where(AiTask.id == task_id))
        task = result.scalar_one_or_none()
        if not task:
            logger.error(f"Task {task_id} not found")
            return

        try:
            # Update status to running
            task.status = "running"
            db.commit()

            client = QwenpawClient(
                base_url=settings.qwenpaw_base_url,
                timeout_seconds=settings.qwenpaw_timeout_seconds,
                api_key=settings.qwenpaw_api_key,
            )

            candidate_result = db.execute(select(Candidate).where(Candidate.id == task.candidate_id))
            candidate = candidate_result.scalar_one()
            candidate_dict = {"name": candidate.name, "phone": candidate.phone, "email": candidate.email}

            if task.task_type == "resume_screening":
                resume_result = db.execute(select(Resume).where(Resume.id == task.target_id))
                resume = resume_result.scalar_one()

                payload = build_resume_screening_payload(
                    position_type=task.position_type or resume.position_type,
                    candidate=candidate_dict,
                    resume_text=resume.raw_text,
                )

                task.request_payload_json = json.dumps(payload, ensure_ascii=False)
                db.commit()

                response = client.run("/run", payload)
                task.response_payload_json = json.dumps(response, ensure_ascii=False)

                parsed = parse_resume_screening_result(response)
                task.normalized_result_json = json.dumps(parsed, ensure_ascii=False)

                # Update resume record
                resume.classification = parsed.get("classification", resume.classification)
                resume.recommendation = parsed.get("recommendation", resume.recommendation)
                resume.total_score = parsed.get("total_score", resume.total_score) or resume.total_score
                resume.ai_result_json = task.normalized_result_json
                resume.ai_report_markdown = parsed.get("report_markdown", "")

                # Update candidate status
                candidate.status = "resume_screened"

                # Create evaluation version
                create_version(
                    db=db,
                    candidate_id=candidate.id,
                    target_type="resume",
                    target_id=resume.id,
                    source="ai",
                    result_json=task.normalized_result_json,
                    report_markdown=parsed.get("report_markdown", ""),
                    input_snapshot_json=json.dumps({"payload": payload}, ensure_ascii=False, default=str),
                )

            elif task.task_type == "interview_evaluation":
                interview_result = db.execute(
                    select(Interview).where(Interview.id == task.target_id)
                )
                interview = interview_result.scalar_one()

                # Get latest resume report
                resume_result = db.execute(
                    select(Resume)
                    .where(Resume.candidate_id == task.candidate_id)
                    .order_by(Resume.created_at.desc())
                )
                latest_resume = resume_result.scalars().first()
                resume_report = latest_resume.ai_report_markdown if latest_resume else ""

                payload = build_interview_evaluation_payload(
                    position_type=task.position_type,
                    round_type=task.round_type,
                    candidate=candidate_dict,
                    resume_report=resume_report,
                    interview_transcript=interview.transcript_text,
                )

                task.request_payload_json = json.dumps(payload, ensure_ascii=False)
                db.commit()

                response = client.run("/run", payload)
                task.response_payload_json = json.dumps(response, ensure_ascii=False)

                parsed = parse_interview_evaluation_result(response)
                task.normalized_result_json = json.dumps(parsed, ensure_ascii=False)

                # Update interview record
                interview.recommendation = parsed.get("recommendation", interview.recommendation)
                interview.total_score = parsed.get("total_score", interview.total_score) or interview.total_score
                interview.ai_result_json = task.normalized_result_json
                interview.ai_report_markdown = parsed.get("report_markdown", "")
                interview.status = "completed"

                # Create evaluation version
                create_version(
                    db=db,
                    candidate_id=candidate.id,
                    target_type="interview",
                    target_id=interview.id,
                    source="ai",
                    result_json=task.normalized_result_json,
                    report_markdown=parsed.get("report_markdown", ""),
                    input_snapshot_json=json.dumps({"payload": payload}, ensure_ascii=False, default=str),
                )

            task.status = "success"
            db.commit()
            logger.info(f"Task {task_id} completed successfully")

        except Exception as e:
            logger.error(f"Task {task_id} failed: {str(e)}")
            task.status = "failed"
            task.error_message = str(e)
            db.commit()
            raise self.retry(exc=e)
