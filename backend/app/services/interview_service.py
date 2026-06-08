from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.interview import Interview
from app.models.candidate import Candidate
from app.models.ai_task import AiTask
from app.core.exceptions import NotFoundError


async def create_interview(db: AsyncSession, candidate_id: int, data) -> Interview:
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

    status_map = {"first": "interview_first", "second": "interview_second", "final": "interview_final"}
    result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    candidate = result.scalar_one()
    candidate.status = status_map.get(data.round_type, candidate.status)

    await db.commit()
    await db.refresh(interview)
    return interview


async def create_evaluate_task(
    db: AsyncSession,
    candidate_id: int,
    interview_id: int,
    position_type: str,
) -> AiTask:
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
        position_type=position_type or "",
        round_type=interview.round_type,
        status="pending",
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)
    return task
