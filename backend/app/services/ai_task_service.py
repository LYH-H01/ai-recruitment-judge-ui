from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.ai_task import AiTask
from app.core.exceptions import NotFoundError


async def get_task(db: AsyncSession, task_id: int) -> AiTask:
    result = await db.execute(select(AiTask).where(AiTask.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise NotFoundError("AI任务未找到")
    return task


async def retry_task(db: AsyncSession, task_id: int) -> AiTask:
    task = await get_task(db, task_id)
    if task.status != "failed":
        raise ValueError("只有失败的任务可以重试")
    task.status = "pending"
    task.error_message = ""
    await db.commit()
    await db.refresh(task)
    return task
