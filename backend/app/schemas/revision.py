from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class RevisionSessionCreate(BaseModel):
    candidate_id: int
    target_type: str
    target_id: int


class RevisionSessionResponse(BaseModel):
    id: int
    candidate_id: int
    target_type: str
    target_id: int
    status: str
    created_by: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class RevisionMessageCreate(BaseModel):
    role: str = Field(..., pattern=r"^(user|assistant)$")
    content: str = ""


class RevisionMessageResponse(BaseModel):
    id: int
    session_id: int
    role: str
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class RevisionMessageListResponse(BaseModel):
    items: list[RevisionMessageResponse]
    total: int
