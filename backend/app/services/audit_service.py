"""审计日志服务 — 记录用户关键操作。"""

import json
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.audit_log import AuditLog


class AuditService:
    """审计日志服务，封装通用操作记录方法。"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def _log(
        self,
        user_id: Optional[int],
        action: str,
        target_type: str,
        target_id: Optional[int] = None,
        before: Optional[dict] = None,
        after: Optional[dict] = None,
    ) -> AuditLog:
        log = AuditLog(
            user_id=user_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            before_json=json.dumps(before, ensure_ascii=False, default=str) if before else "",
            after_json=json.dumps(after, ensure_ascii=False, default=str) if after else "",
        )
        self.db.add(log)
        await self.db.commit()
        return log

    async def user_login(self, user_id: int, username: str) -> AuditLog:
        return await self._log(
            user_id=user_id,
            action="user_login",
            target_type="user",
            target_id=user_id,
            after={"username": username},
        )

    async def user_create(self, user_id: int, target_user_id: int, details: dict) -> AuditLog:
        return await self._log(
            user_id=user_id,
            action="user_create",
            target_type="user",
            target_id=target_user_id,
            after=details,
        )

    async def user_update(self, user_id: int, target_user_id: int, before: dict, after: dict) -> AuditLog:
        return await self._log(
            user_id=user_id,
            action="user_update",
            target_type="user",
            target_id=target_user_id,
            before=before,
            after=after,
        )

    async def candidate_create(self, user_id: int, candidate_id: int, details: dict) -> AuditLog:
        return await self._log(
            user_id=user_id,
            action="candidate_create",
            target_type="candidate",
            target_id=candidate_id,
            after=details,
        )

    async def candidate_update(self, user_id: int, candidate_id: int, before: dict, after: dict) -> AuditLog:
        return await self._log(
            user_id=user_id,
            action="candidate_update",
            target_type="candidate",
            target_id=candidate_id,
            before=before,
            after=after,
        )

    async def candidate_delete(self, user_id: int, candidate_id: int, details: dict) -> AuditLog:
        return await self._log(
            user_id=user_id,
            action="candidate_delete",
            target_type="candidate",
            target_id=candidate_id,
            before=details,
        )

    async def interview_create(self, user_id: int, interview_id: int, candidate_id: int, details: dict) -> AuditLog:
        return await self._log(
            user_id=user_id,
            action="interview_create",
            target_type="interview",
            target_id=interview_id,
            after={"candidate_id": candidate_id, **details},
        )

    async def interview_delete(self, user_id: int, interview_id: int, candidate_id: int) -> AuditLog:
        return await self._log(
            user_id=user_id,
            action="interview_delete",
            target_type="interview",
            target_id=interview_id,
            after={"candidate_id": candidate_id},
        )

    async def resume_upload(self, user_id: int, resume_id: int, candidate_id: int, filename: str) -> AuditLog:
        return await self._log(
            user_id=user_id,
            action="resume_upload",
            target_type="resume",
            target_id=resume_id,
            after={"candidate_id": candidate_id, "filename": filename},
        )

    async def resume_delete(self, user_id: int, resume_id: int, candidate_id: int) -> AuditLog:
        return await self._log(
            user_id=user_id,
            action="resume_delete",
            target_type="resume",
            target_id=resume_id,
            after={"candidate_id": candidate_id},
        )
