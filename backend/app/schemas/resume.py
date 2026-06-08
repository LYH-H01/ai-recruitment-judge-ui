from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ResumeUploadResponse(BaseModel):
    id: int
    candidate_id: int
    file_asset_id: Optional[int] = None
    original_name: str = ""
    created_at: datetime


class ResumeResponse(BaseModel):
    id: int
    candidate_id: int
    file_asset_id: Optional[int] = None
    raw_text: str = ""
    position_type: str = ""
    classification: str = ""
    recommendation: str = ""
    total_score: Optional[int] = None
    ai_result_json: str = ""
    ai_report_markdown: str = ""
    skill_name: str = ""
    model_version: str = ""
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AnalyzeRequest(BaseModel):
    position_type: str = ""


class AnalyzeResponse(BaseModel):
    task_id: int
    status: str = "pending"
    message: str = "AI分析任务已创建"
