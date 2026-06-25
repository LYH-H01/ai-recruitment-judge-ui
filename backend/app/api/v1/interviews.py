import logging
import threading
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete as sa_delete, desc
from app.db.session import get_db
from app.models.interview import Interview

logger = logging.getLogger(__name__)
from app.models.candidate import Candidate
from app.models.resume import Resume
from app.models.ai_task import AiTask
from app.models.user import User
from app.schemas.interview import InterviewCreate, InterviewResponse, EvaluateRequest, EvaluateResponse
from app.core.exceptions import NotFoundError
from app.core.security import get_current_user
from app.core.permissions import get_candidate_or_403
from app.services.audit_service import AuditService
from app.workers.ai_tasks import normalize_position_type, process_ai_task

router = APIRouter(prefix="/candidates/{candidate_id}/interviews", tags=["面试"])


async def _refresh_candidate_status(db: AsyncSession, candidate_id: int):
    candidate_result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    candidate = candidate_result.scalar_one_or_none()
    if not candidate:
        return

    latest_interview_result = await db.execute(
        select(Interview).where(Interview.candidate_id == candidate_id).order_by(desc(Interview.created_at)).limit(1)
    )
    latest_interview = latest_interview_result.scalar_one_or_none()
    if latest_interview:
        status_map = {"first": "interview_first", "second": "interview_second", "final": "interview_final"}
        candidate.status = status_map.get(latest_interview.round_type, candidate.status)
        return

    latest_resume_result = await db.execute(
        select(Resume).where(Resume.candidate_id == candidate_id).order_by(desc(Resume.created_at)).limit(1)
    )
    latest_resume = latest_resume_result.scalar_one_or_none()
    if latest_resume:
        candidate.status = "resume_screened" if latest_resume.total_score is not None else "resume_uploaded"
    else:
        candidate.status = "new"


@router.post("", response_model=InterviewResponse, status_code=201)
async def create_interview(
    candidate_id: int,
    data: InterviewCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    candidate = await get_candidate_or_403(candidate_id, current_user, db)

    round_names = {"first": "初试", "second": "复试", "final": "终试"}
    interview = Interview(
        candidate_id=candidate_id,
        round_type=data.round_type,
        round_name=data.round_name or round_names.get(data.round_type, ""),
        interviewer=data.interviewer,
        interview_time=data.interview_time,
        transcript_text=data.transcript_text,
    )
    db.add(interview)

    # Update candidate status
    status_map = {"first": "interview_first", "second": "interview_second", "final": "interview_final"}
    candidate.status = status_map.get(data.round_type, candidate.status)

    await db.commit()
    await db.refresh(interview)

    # 审计日志
    audit = AuditService(db)
    await audit.interview_create(
        current_user.id, interview.id, candidate_id,
        {"round_type": interview.round_type, "round_name": interview.round_name},
    )

    return interview


@router.get("", response_model=list[InterviewResponse])
async def list_interviews(
    candidate_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await get_candidate_or_403(candidate_id, current_user, db)
    result = await db.execute(
        select(Interview).where(Interview.candidate_id == candidate_id).order_by(Interview.created_at)
    )
    return result.scalars().all()


@router.post("/{interview_id}/evaluate", response_model=EvaluateResponse)
async def evaluate_interview(
    candidate_id: int,
    interview_id: int,
    req: EvaluateRequest = EvaluateRequest(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    candidate = await get_candidate_or_403(candidate_id, current_user, db)
    result = await db.execute(
        select(Interview).where(Interview.id == interview_id, Interview.candidate_id == candidate_id)
    )
    interview = result.scalar_one_or_none()
    if not interview:
        raise NotFoundError("面试记录未找到")
    position_type = normalize_position_type(candidate.position_type)

    task = AiTask(
        task_type="interview_evaluation",
        candidate_id=candidate_id,
        target_type="interview",
        target_id=interview_id,
        position_type=position_type,
        round_type=interview.round_type,
        status="pending",
        request_payload_json='{"status": "created"}',
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)

    # Always run task inline in a daemon thread (Celery/Redis not available in dev)
    logger.info(f"Running task {task.id} in background thread")
    threading.Thread(target=process_ai_task.run, args=(task.id,), daemon=True).start()

    return EvaluateResponse(task_id=task.id, status="pending", message="AI面试评价任务已创建")


@router.get("/{interview_id}", response_model=InterviewResponse)
async def get_interview(
    candidate_id: int,
    interview_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await get_candidate_or_403(candidate_id, current_user, db)
    result = await db.execute(
        select(Interview).where(Interview.id == interview_id, Interview.candidate_id == candidate_id)
    )
    interview = result.scalar_one_or_none()
    if not interview:
        raise NotFoundError("面试记录未找到")
    return interview


@router.delete("/{interview_id}", status_code=204)
async def delete_interview(
    candidate_id: int,
    interview_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await get_candidate_or_403(candidate_id, current_user, db)
    result = await db.execute(
        select(Interview).where(Interview.id == interview_id, Interview.candidate_id == candidate_id)
    )
    interview = result.scalar_one_or_none()
    if not interview:
        raise NotFoundError("面试记录未找到")

    await db.execute(
        sa_delete(AiTask).where(
            AiTask.candidate_id == candidate_id,
            AiTask.target_type == "interview",
            AiTask.target_id == interview_id,
        )
    )
    await db.execute(
        sa_delete(Interview).where(
            Interview.id == interview_id,
            Interview.candidate_id == candidate_id,
        )
    )
    await db.flush()
    await _refresh_candidate_status(db, candidate_id)
    await db.commit()

    # 审计日志
    audit = AuditService(db)
    await audit.interview_delete(current_user.id, interview_id, candidate_id)
