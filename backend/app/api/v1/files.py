from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.session import get_db
from app.models.file_asset import FileAsset
from app.models.user import User
from app.core.exceptions import NotFoundError
from app.core.security import get_current_user
from app.core.permissions import get_candidate_or_403
import os

router = APIRouter(prefix="/files", tags=["文件"])


@router.get("/{file_id}")
async def get_file(
    file_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(FileAsset).where(FileAsset.id == file_id))
    asset = result.scalar_one_or_none()
    if not asset:
        raise NotFoundError("文件未找到")

    # 校验候选人维度的文件访问权限
    await get_candidate_or_403(asset.candidate_id, current_user, db)

    if not os.path.exists(asset.storage_path):
        raise NotFoundError("文件已丢失")

    return FileResponse(
        path=asset.storage_path,
        filename=asset.original_name,
        media_type=asset.mime_type or "application/octet-stream",
        content_disposition_type="inline",
    )
