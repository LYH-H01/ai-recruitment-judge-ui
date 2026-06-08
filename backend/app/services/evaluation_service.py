from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.evaluation_version import EvaluationVersion
from app.schemas.evaluation import EvaluationVersionResponse


async def get_versions(
    db: AsyncSession,
    candidate_id: int,
    target_type: str,
    target_id: int,
) -> list[EvaluationVersion]:
    result = await db.execute(
        select(EvaluationVersion)
        .where(
            EvaluationVersion.candidate_id == candidate_id,
            EvaluationVersion.target_type == target_type,
            EvaluationVersion.target_id == target_id,
        )
        .order_by(EvaluationVersion.version_no.desc())
    )
    return result.scalars().all()


async def create_version(
    db: AsyncSession,
    candidate_id: int,
    target_type: str,
    target_id: int,
    source: str,
    result_json: str,
    report_markdown: str,
    change_reason: str = "",
    created_by: int | None = None,
    input_snapshot_json: str = "",
) -> EvaluationVersion:
    # Get next version number
    result = await db.execute(
        select(func.coalesce(func.max(EvaluationVersion.version_no), 0))
        .where(
            EvaluationVersion.candidate_id == candidate_id,
            EvaluationVersion.target_type == target_type,
            EvaluationVersion.target_id == target_id,
        )
    )
    max_version = result.scalar() or 0

    version = EvaluationVersion(
        candidate_id=candidate_id,
        target_type=target_type,
        target_id=target_id,
        version_no=max_version + 1,
        source=source,
        input_snapshot_json=input_snapshot_json,
        result_json=result_json,
        report_markdown=report_markdown,
        change_reason=change_reason,
        created_by=created_by,
    )
    db.add(version)
    await db.commit()
    await db.refresh(version)
    return version
