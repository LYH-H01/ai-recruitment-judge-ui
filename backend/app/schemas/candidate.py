from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class CandidateCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=64)
    phone: str = ""
    email: str = ""
    gender: str = ""
    age: Optional[int] = None
    city: str = ""
    current_company: str = ""
    target_position: str = ""
    position_type: str = ""  # 仅 superadmin/team_leader 可手动指定
    source: str = ""


class CandidateUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    gender: Optional[str] = None
    age: Optional[int] = None
    city: Optional[str] = None
    current_company: Optional[str] = None
    target_position: Optional[str] = None
    position_type: Optional[str] = None
    source: Optional[str] = None
    status: Optional[str] = None


class CandidateResponse(BaseModel):
    id: int
    name: str
    phone: str
    email: str
    gender: str
    age: Optional[int] = None
    city: str
    current_company: str
    target_position: str
    position_type: str
    source: str
    status: str
    creator_id: Optional[int] = None
    classification: str = ""
    total_score: Optional[int] = None
    resume_count: int = 0
    resume_report_count: int = 0
    interview_count: int = 0
    interview_report_count: int = 0
    latest_interview_round: str = ""
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CandidateListResponse(BaseModel):
    items: list[CandidateResponse]
    total: int
    page: int
    page_size: int


class TimelineEvent(BaseModel):
    id: int
    action: str
    target_type: str
    target_id: Optional[int] = None
    description: str = ""
    created_at: datetime


class CandidateTimelineResponse(BaseModel):
    candidate_id: int
    events: list[TimelineEvent]
