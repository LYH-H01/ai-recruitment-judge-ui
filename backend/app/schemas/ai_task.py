from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class AiTaskResponse(BaseModel):
    id: int
    task_type: str
    candidate_id: int
    target_type: str = ""
    target_id: Optional[int] = None
    position_type: str = ""
    round_type: str = ""
    status: str
    request_payload_json: str = ""
    response_payload_json: str = ""
    normalized_result_json: str = ""
    error_message: str = ""
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
