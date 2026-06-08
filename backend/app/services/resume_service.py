from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.resume import Resume
from app.models.candidate import Candidate
from app.models.ai_task import AiTask
from app.core.exceptions import NotFoundError


async def get_resume(db: AsyncSession, resume_id: int) -> Resume:
    result = await db.execute(select(Resume).where(Resume.id == resume_id))
    resume = result.scalar_one_or_none()
    if not resume:
        raise NotFoundError("简历未找到")
    return resume


async def create_analyze_task(
    db: AsyncSession,
    candidate_id: int,
    resume_id: int,
    position_type: str,
) -> AiTask:
    resume = await get_resume(db, resume_id)
    task = AiTask(
        task_type="resume_screening",
        candidate_id=candidate_id,
        target_type="resume",
        target_id=resume_id,
        position_type=position_type or resume.position_type or "",
        status="pending",
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)
    return task
