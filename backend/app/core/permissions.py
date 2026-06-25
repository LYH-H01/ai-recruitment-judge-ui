"""权限校验工具函数 — 候选人数据级权限的公共依赖。"""

from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.session import get_db
from app.models.candidate import Candidate
from app.models.user import User
from app.core.security import (
    get_current_user, DEPARTMENT_POSITION_MAP,
)


def check_candidate_permission(user: User, candidate: Candidate):
    """校验当前用户是否有权访问单个候选人。

    - superadmin: 可访问全部
    - team_leader: 仅本部门（按 position_type 匹配）
    - hr: 仅自己创建的
    """
    if user.role == "superadmin":
        return
    if user.role == "team_leader":
        expected_position = DEPARTMENT_POSITION_MAP.get(user.department)
        if candidate.position_type == expected_position:
            return
    if user.role == "hr" and candidate.creator_id == user.id:
        return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="您没有权限访问该候选人信息",
    )


async def get_candidate_or_403(
    candidate_id: int,
    current_user: User,
    db: AsyncSession,
) -> Candidate:
    """查询候选人并校验数据级权限，失败抛 403。"""
    result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    candidate = result.scalar_one_or_none()
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="候选人未找到",
        )
    check_candidate_permission(current_user, candidate)
    return candidate


async def require_candidate_access(
    candidate_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Candidate:
    """FastAPI 依赖：对路径中的 candidate_id 做权限校验并返回候选人。

    用法::

        @router.get("/{candidate_id}/interviews")
        async def list_interviews(
            candidate: Candidate = Depends(require_candidate_access),
            ...
        ):
    """
    return await get_candidate_or_403(candidate_id, current_user, db)
