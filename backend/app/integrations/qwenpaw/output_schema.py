"""Standardized output schema definitions for qwenpaw responses."""
from typing import Optional
from pydantic import BaseModel


class ScoreItem(BaseModel):
    name: str
    score: int
    max_score: int = 100


class ResumeScreeningResult(BaseModel):
    task_type: str = "resume_screening"
    position_type: str = ""
    candidate_name: str = ""
    classification: str = ""  # 黑名单 / 灰名单 / 白名单
    recommendation: str = ""
    total_score: Optional[int] = None
    scores: list[ScoreItem] = []
    highlights: list[str] = []
    risk_points: list[str] = []
    report_markdown: str = ""


class InterviewEvaluationResult(BaseModel):
    task_type: str = "interview_evaluation"
    position_type: str = ""
    candidate_name: str = ""
    round_type: str = ""
    recommendation: str = ""
    total_score: Optional[int] = None
    scores: list[ScoreItem] = []
    highlights: list[str] = []
    risk_points: list[str] = []
    report_markdown: str = ""
