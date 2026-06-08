from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class InterviewCreate(BaseModel):
    round_type: str = Field(..., pattern=r"^(first|second|final)$")
    round_name: str = ""
    interviewer: str = ""
    interview_time: Optional[datetime] = None
    transcript_text: str = ""


class InterviewResponse(BaseModel):
    id: int
    candidate_id: int
    round_type: str
    round_name: str
    interviewer: str
    interview_time: Optional[datetime] = None
    transcript_text: str = ""
    recommendation: str = ""
    total_score: Optional[int] = None
    ai_result_json: str = ""
    ai_report_markdown: str = ""
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class EvaluateRequest(BaseModel):
    position_type: str = ""


class EvaluateResponse(BaseModel):
    task_id: int
    status: str = "pending"
    message: str = "AI面试评价任务已创建"
