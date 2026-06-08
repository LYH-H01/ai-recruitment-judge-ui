from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.file_asset import FileAsset
from app.core.exceptions import NotFoundError
import os


async def get_file(db: AsyncSession, file_id: int) -> FileAsset:
    result = await db.execute(select(FileAsset).where(FileAsset.id == file_id))
    asset = result.scalar_one_or_none()
    if not asset:
        raise NotFoundError("文件未找到")
    if not os.path.exists(asset.storage_path):
        raise NotFoundError("文件已丢失")
    return asset
