from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.session import get_db
from app.models.ai_task import AiTask
from app.schemas.ai_task import AiTaskResponse
from app.core.exceptions import NotFoundError

router = APIRouter(prefix="/ai-tasks", tags=["AI任务"])


@router.get("/{task_id}", response_model=AiTaskResponse)
async def get_ai_task(task_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(AiTask).where(AiTask.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise NotFoundError("AI任务未找到")
    return task


@router.post("/{task_id}/retry")
async def retry_ai_task(task_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(AiTask).where(AiTask.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise NotFoundError("AI任务未找到")
    if task.status != "failed":
        raise ValueError("只有失败的任务可以重试")

    task.status = "pending"
    task.error_message = ""
    await db.commit()
    return {"status": "pending", "message": "任务已重置为待处理状态"}
