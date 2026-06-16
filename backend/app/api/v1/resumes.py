import logging
import threading
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.session import get_db
from app.models.resume import Resume
from app.core.config import settings

logger = logging.getLogger(__name__)
from app.models.file_asset import FileAsset
from app.models.candidate import Candidate
from app.models.ai_task import AiTask
from app.schemas.resume import ResumeResponse, ResumeUploadResponse, AnalyzeRequest, AnalyzeResponse
from app.core.exceptions import NotFoundError
from app.workers.ai_tasks import normalize_position_type, process_ai_task
import aiofiles
import os
from app.core.config import settings

router = APIRouter(prefix="/candidates/{candidate_id}/resumes", tags=["简历"])


@router.post("/upload", response_model=ResumeUploadResponse, status_code=201)
async def upload_resume(
    candidate_id: int,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    # Check candidate exists
    result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    candidate = result.scalar_one_or_none()
    if not candidate:
        raise NotFoundError("候选人未找到")

    # Save file
    upload_dir = settings.upload_dir
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, f"{candidate_id}_{file.filename}")
    async with aiofiles.open(file_path, "wb") as f:
        content = await file.read()
        await f.write(content)

    # Create file asset
    asset = FileAsset(
        candidate_id=candidate_id,
        file_type="resume",
        original_name=file.filename or "unknown",
        storage_path=file_path,
        mime_type=file.content_type or "application/octet-stream",
        size=len(content),
    )
    db.add(asset)
    await db.flush()

    # Create resume record
    resume = Resume(
        candidate_id=candidate_id,
        file_asset_id=asset.id,
        raw_text="",
        position_type=normalize_position_type(candidate.position_type),
    )
    db.add(resume)

    # Update candidate status
    if candidate.status == "new":
        candidate.status = "resume_uploaded"

    await db.commit()
    await db.refresh(resume)
    return ResumeUploadResponse(
        id=resume.id,
        candidate_id=resume.candidate_id,
        file_asset_id=resume.file_asset_id,
        original_name=asset.original_name,
        created_at=resume.created_at,
    )


@router.get("", response_model=list[ResumeResponse])
async def list_resumes(candidate_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Resume).where(Resume.candidate_id == candidate_id).order_by(Resume.created_at.desc())
    )
    return result.scalars().all()


@router.post("/{resume_id}/analyze", response_model=AnalyzeResponse)
async def analyze_resume(
    candidate_id: int,
    resume_id: int,
    req: AnalyzeRequest = AnalyzeRequest(),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Resume).where(Resume.id == resume_id, Resume.candidate_id == candidate_id))
    resume = result.scalar_one_or_none()
    if not resume:
        raise NotFoundError("简历未找到")

    candidate_result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    candidate = candidate_result.scalar_one()
    position_type = normalize_position_type(resume.position_type or candidate.position_type)

    # Create AI task
    task = AiTask(
        task_type="resume_screening",
        candidate_id=candidate_id,
        target_type="resume",
        target_id=resume_id,
        position_type=position_type,
        status="pending",
        request_payload_json='{"status": "created"}',
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)

    # Always run task inline in a daemon thread (Celery/Redis not available in dev)
    logger.info(f"Running task {task.id} in background thread")
    threading.Thread(target=process_ai_task.run, args=(task.id,), daemon=True).start()

    return AnalyzeResponse(task_id=task.id, status="pending", message="AI简历分析任务已创建")


@router.get("/{resume_id}", response_model=ResumeResponse)
async def get_resume(candidate_id: int, resume_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Resume).where(Resume.id == resume_id, Resume.candidate_id == candidate_id))
    resume = result.scalar_one_or_none()
    if not resume:
        raise NotFoundError("简历未找到")
    return resume
