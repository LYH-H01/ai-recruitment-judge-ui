from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.revision import RevisionSession, RevisionMessage
from app.core.exceptions import NotFoundError


async def create_session(
    db: AsyncSession,
    candidate_id: int,
    target_type: str,
    target_id: int,
    created_by: int | None = None,
) -> RevisionSession:
    session = RevisionSession(
        candidate_id=candidate_id,
        target_type=target_type,
        target_id=target_id,
        created_by=created_by,
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session


async def add_message(
    db: AsyncSession,
    session_id: int,
    role: str,
    content: str,
) -> RevisionMessage:
    result = await db.execute(select(RevisionSession).where(RevisionSession.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise NotFoundError("修正会话未找到")
    if session.status != "active":
        raise ValueError("会话已结束，无法添加消息")

    msg = RevisionMessage(session_id=session_id, role=role, content=content)
    db.add(msg)
    await db.commit()
    await db.refresh(msg)
    return msg


async def apply_session(db: AsyncSession, session_id: int) -> RevisionSession:
    result = await db.execute(select(RevisionSession).where(RevisionSession.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise NotFoundError("修正会话未找到")

    session.status = "applied"
    await db.commit()
    await db.refresh(session)
    return session
