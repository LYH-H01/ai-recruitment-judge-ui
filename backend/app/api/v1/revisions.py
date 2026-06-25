from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.session import get_db
from app.models.revision import RevisionSession, RevisionMessage
from app.models.candidate import Candidate
from app.models.user import User
from app.schemas.revision import (
    RevisionSessionCreate, RevisionSessionResponse,
    RevisionMessageCreate, RevisionMessageResponse,
    RevisionMessageListResponse,
)
from app.core.exceptions import NotFoundError
from app.core.security import get_current_user
from app.core.permissions import get_candidate_or_403

router = APIRouter(prefix="/revisions", tags=["修正"])


async def _get_session_or_403(session_id: int, current_user: User, db: AsyncSession) -> RevisionSession:
    """查询修订会话并校验候选人级权限。"""
    result = await db.execute(select(RevisionSession).where(RevisionSession.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise NotFoundError("修正会话未找到")
    await get_candidate_or_403(session.candidate_id, current_user, db)
    return session


@router.post("", response_model=RevisionSessionResponse, status_code=201)
async def create_revision_session(
    data: RevisionSessionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await get_candidate_or_403(data.candidate_id, current_user, db)

    session = RevisionSession(**data.model_dump())
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session


@router.post("/{session_id}/messages", response_model=RevisionMessageResponse, status_code=201)
async def add_revision_message(
    session_id: int,
    data: RevisionMessageCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = await _get_session_or_403(session_id, current_user, db)
    if session.status != "active":
        raise ValueError("会话已结束，无法添加消息")

    msg = RevisionMessage(session_id=session_id, role=data.role, content=data.content)
    db.add(msg)
    await db.commit()
    await db.refresh(msg)
    return msg


@router.get("/{session_id}", response_model=RevisionSessionResponse)
async def get_revision_session(
    session_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = await _get_session_or_403(session_id, current_user, db)
    return session


@router.get("/{session_id}/messages", response_model=RevisionMessageListResponse)
async def list_revision_messages(
    session_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = await _get_session_or_403(session_id, current_user, db)
    result = await db.execute(
        select(RevisionMessage).where(RevisionMessage.session_id == session_id).order_by(RevisionMessage.created_at)
    )
    items = result.scalars().all()
    return RevisionMessageListResponse(items=[RevisionMessageResponse.model_validate(m) for m in items], total=len(items))


@router.post("/{session_id}/apply")
async def apply_revision(
    session_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = await _get_session_or_403(session_id, current_user, db)
    session.status = "applied"
    await db.commit()
    return {"status": "applied", "message": "修正已确认入档"}
