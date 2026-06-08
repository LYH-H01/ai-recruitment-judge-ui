from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class EvaluationVersionResponse(BaseModel):
    id: int
    candidate_id: int
    target_type: str
    target_id: int
    version_no: int
    source: str
    input_snapshot_json: str = ""
    result_json: str = ""
    report_markdown: str = ""
    change_reason: str = ""
    created_by: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class EvaluationVersionListResponse(BaseModel):
    items: list[EvaluationVersionResponse]
    total: int
