import threading
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.session import get_db
from app.models.ai_task import AiTask
from app.models.user import User
from app.schemas.ai_task import AiTaskResponse
from app.core.exceptions import NotFoundError
from app.core.security import get_current_user
from app.core.permissions import get_candidate_or_403
from app.workers.ai_tasks import process_ai_task

router = APIRouter(prefix="/ai-tasks", tags=["AI任务"])


async def _check_ai_task_permission(task_id: int, current_user: User, db: AsyncSession) -> AiTask:
    """查询 AI 任务并校验候选人级权限。"""
    result = await db.execute(select(AiTask).where(AiTask.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise NotFoundError("AI任务未找到")
    # 通过 candidate_id 校验数据级权限
    await get_candidate_or_403(task.candidate_id, current_user, db)
    return task


@router.get("/{task_id}", response_model=AiTaskResponse)
async def get_ai_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = await _check_ai_task_permission(task_id, current_user, db)
    return task


@router.post("/{task_id}/retry")
async def retry_ai_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = await _check_ai_task_permission(task_id, current_user, db)
    if task.status == "success":
        raise ValueError("已完成的任务不需要重试")

    task.status = "pending"
    task.error_message = ""
    await db.commit()
    threading.Thread(target=process_ai_task.run, args=(task.id,), daemon=True).start()
    return {"status": "pending", "message": "任务已重置为待处理状态"}
