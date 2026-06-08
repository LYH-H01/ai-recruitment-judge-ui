from sqlalchemy.ext.asyncio import AsyncSession
from app.models.audit_log import AuditLog


async def log_action(
    db: AsyncSession,
    user_id: int | None,
    action: str,
    target_type: str,
    target_id: int | None = None,
    before_json: str = "",
    after_json: str = "",
) -> AuditLog:
    log = AuditLog(
        user_id=user_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        before_json=before_json,
        after_json=after_json,
    )
    db.add(log)
    await db.commit()
    return log
