from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.session import get_db
from app.models.interview import Interview
from app.models.candidate import Candidate
from app.models.resume import Resume
from app.models.ai_task import AiTask
from app.schemas.interview import InterviewCreate, InterviewResponse, EvaluateRequest, EvaluateResponse
from app.core.exceptions import NotFoundError
from app.workers.ai_tasks import process_ai_task

router = APIRouter(prefix="/candidates/{candidate_id}/interviews", tags=["面试"])


@router.post("", response_model=InterviewResponse, status_code=201)
async def create_interview(
    candidate_id: int,
    data: InterviewCreate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    if not result.scalar_one_or_none():
        raise NotFoundError("候选人未找到")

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
    candidate_result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    candidate = candidate_result.scalar_one()
    candidate.status = status_map.get(data.round_type, candidate.status)

    await db.commit()
    await db.refresh(interview)
    return interview


@router.get("", response_model=list[InterviewResponse])
async def list_interviews(candidate_id: int, db: AsyncSession = Depends(get_db)):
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
):
    result = await db.execute(
        select(Interview).where(Interview.id == interview_id, Interview.candidate_id == candidate_id)
    )
    interview = result.scalar_one_or_none()
    if not interview:
        raise NotFoundError("面试记录未找到")

    task = AiTask(
        task_type="interview_evaluation",
        candidate_id=candidate_id,
        target_type="interview",
        target_id=interview_id,
        position_type=req.position_type or "",
        round_type=interview.round_type,
        status="pending",
        request_payload_json='{"status": "created"}',
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)

    # Dispatch to Celery worker
    process_ai_task.delay(task.id)

    return EvaluateResponse(task_id=task.id, status="pending", message="AI面试评价任务已创建")


@router.get("/{interview_id}", response_model=InterviewResponse)
async def get_interview(candidate_id: int, interview_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Interview).where(Interview.id == interview_id, Interview.candidate_id == candidate_id)
    )
    interview = result.scalar_one_or_none()
    if not interview:
        raise NotFoundError("面试记录未找到")
    return interview
