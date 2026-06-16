"""Strict Pydantic schemas for structured QwenPaw report output.

These schemas define the contract between QwenPaw's JSON output and our backend.
Backend validates against these schemas, then renders deterministic Markdown reports.

Following the structured delivery plan: QwenPaw → JSON → Schema validation → Markdown template → DB.
"""

from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, field_validator


# ──────────────────────────────────────────────
#  Enums
# ──────────────────────────────────────────────

class ClassificationEnum(str, Enum):
    whitelist = "whitelist"
    graylist = "graylist"
    blacklist = "blacklist"


class RecommendationEnum(str, Enum):
    strong_recommend = "strong_recommend"
    recommend = "recommend"
    pending = "pending"
    not_recommend = "not_recommend"


class InterviewRecommendationEnum(str, Enum):
    pass_ = "pass"
    next_round = "next_round"
    pending = "pending"
    not_recommend = "not_recommend"


class EvidenceTypeEnum(str, Enum):
    resume = "resume"
    interview = "interview"


# ──────────────────────────────────────────────
#  Nested schemas
# ──────────────────────────────────────────────

class ScoreItemSchema(BaseModel):
    """A single scoring dimension."""
    name: str = Field(..., min_length=1, description="Dimension name, e.g. 岗位匹配度")
    score: int = Field(..., ge=0, le=100, description="Score out of max_score")
    max_score: int = Field(100, ge=1, le=100, description="Maximum possible score")
    comment: str = Field("", description="Optional comment or rationale")


class PositionMatchSchema(BaseModel):
    """Overall position-fit assessment."""
    score: int = Field(..., ge=0, le=100, description="Position match score")
    comment: str = Field("", description="Assessment comment")


class EvidenceSchema(BaseModel):
    """A concrete evidence item supporting an assessment."""
    type: EvidenceTypeEnum = EvidenceTypeEnum.resume
    quote: str = Field(..., min_length=1, description="Direct quote from resume or interview")
    reason: str = Field("", description="Why this quote supports the assessment")


# ──────────────────────────────────────────────
#  Report schemas
# ──────────────────────────────────────────────

SUPPORTED_SCHEMA_VERSIONS = {"resume_screening.v1", "interview_evaluation.v1"}


class ResumeScreeningResultV1(BaseModel):
    """Structured resume screening report — resume_screening.v1."""
    schema_version: str = "resume_screening.v1"
    candidate_summary: str = Field(..., min_length=10, description="2-4 sentence summary of candidate background")

    classification: ClassificationEnum
    recommendation: RecommendationEnum
    total_score: int = Field(..., ge=0, le=100, description="Overall score out of 100")

    position_match: Optional[PositionMatchSchema] = None
    scores: list[ScoreItemSchema] = Field(..., min_length=1, description="At least one scoring dimension")

    highlights: list[str] = Field(..., min_length=1, description="Candidate strengths relevant to the position")
    risk_points: list[str] = Field(default_factory=list, description="Concerns or items to verify in interview")
    interview_focus: list[str] = Field(default_factory=list, description="Suggested interview questions or focus areas")
    evidence: list[EvidenceSchema] = Field(default_factory=list, description="Concrete quotes supporting assessment")

    @field_validator("scores")
    @classmethod
    def validate_scores(cls, v: list) -> list:
        if len(v) < 1:
            raise ValueError("At least one score dimension is required")
        return v

    @field_validator("schema_version")
    @classmethod
    def validate_version(cls, v: str) -> str:
        if v not in SUPPORTED_SCHEMA_VERSIONS:
            raise ValueError(f"Unsupported schema_version: {v}. Supported: {SUPPORTED_SCHEMA_VERSIONS}")
        return v


class InterviewEvaluationResultV1(BaseModel):
    """Structured interview evaluation report — interview_evaluation.v1."""
    schema_version: str = "interview_evaluation.v1"
    candidate_summary: str = Field(..., min_length=10, description="2-4 sentence summary of interview performance")

    recommendation: InterviewRecommendationEnum
    total_score: int = Field(..., ge=0, le=100, description="Overall score out of 100")

    scores: list[ScoreItemSchema] = Field(..., min_length=1, description="At least one scoring dimension")

    highlights: list[str] = Field(..., min_length=1, description="Candidate strengths observed in interview")
    risk_points: list[str] = Field(default_factory=list, description="Concerns or development areas")
    interview_focus: list[str] = Field(default_factory=list, description="Follow-up areas for next round")

    evidence: list[EvidenceSchema] = Field(default_factory=list, description="Concrete quotes from interview")

    @field_validator("scores")
    @classmethod
    def validate_scores(cls, v: list) -> list:
        if len(v) < 1:
            raise ValueError("At least one score dimension is required")
        return v

    @field_validator("schema_version")
    @classmethod
    def validate_version(cls, v: str) -> str:
        if v not in SUPPORTED_SCHEMA_VERSIONS:
            raise ValueError(f"Unsupported schema_version: {v}. Supported: {SUPPORTED_SCHEMA_VERSIONS}")
        return v
