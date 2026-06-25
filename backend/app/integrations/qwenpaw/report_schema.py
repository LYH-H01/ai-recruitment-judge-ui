"""Strict schemas for structured QwenPaw report output.

These schemas are the contract between QwenPaw's JSON output and backend
storage/rendering. The frontend should only display Markdown rendered from data
that passed these schemas.
"""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator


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


class ScoreItemSchema(BaseModel):
    """A single scoring dimension."""

    name: str = Field(..., min_length=1, description="Dimension name")
    score: int = Field(..., ge=0, le=100, description="Score out of max_score")
    max_score: int = Field(100, ge=1, le=100, description="Maximum possible score")
    comment: str = Field("", description="Comment or rationale")


class PositionMatchSchema(BaseModel):
    """Overall position-fit assessment."""

    score: int = Field(..., ge=0, le=100, description="Position match score")
    comment: str = Field("", description="Assessment comment")


class EvidenceSchema(BaseModel):
    """A concrete evidence item supporting an assessment."""

    type: EvidenceTypeEnum
    quote: str = Field(..., min_length=1, description="Direct quote from resume or interview")
    reason: str = Field("", description="Why this quote supports the assessment")


SUPPORTED_SCHEMA_VERSIONS = {"resume_screening.v1", "interview_evaluation.v1"}


class ResumeScreeningResultV1(BaseModel):
    """Structured resume screening report: resume_screening.v1."""

    schema_version: str = "resume_screening.v1"
    candidate_summary: str = Field(..., min_length=10, description="2-4 sentence candidate summary")

    classification: ClassificationEnum
    recommendation: RecommendationEnum
    total_score: int = Field(..., ge=0, le=100, description="Overall score out of 100")

    position_match: Optional[PositionMatchSchema] = None
    scores: list[ScoreItemSchema] = Field(..., min_length=1)

    highlights: list[str] = Field(..., min_length=1)
    risk_points: list[str] = Field(default_factory=list)
    interview_focus: list[str] = Field(default_factory=list)
    evidence: list[EvidenceSchema] = Field(default_factory=list)

    @field_validator("schema_version")
    @classmethod
    def validate_version(cls, value: str) -> str:
        if value != "resume_screening.v1":
            raise ValueError("schema_version must be resume_screening.v1")
        return value

    @model_validator(mode="after")
    def validate_evidence_types(self):
        invalid = [item.type for item in self.evidence if item.type != EvidenceTypeEnum.resume]
        if invalid:
            raise ValueError("resume_screening.v1 evidence.type must be resume")
        return self


class InterviewEvaluationResultV1(BaseModel):
    """Structured interview evaluation report: interview_evaluation.v1."""

    schema_version: str = "interview_evaluation.v1"
    candidate_summary: str = Field(..., min_length=10, description="2-4 sentence interview summary")

    recommendation: InterviewRecommendationEnum
    total_score: int = Field(..., ge=0, le=100, description="Overall score out of 100")

    scores: list[ScoreItemSchema] = Field(..., min_length=1)

    highlights: list[str] = Field(..., min_length=1)
    risk_points: list[str] = Field(default_factory=list)
    interview_focus: list[str] = Field(default_factory=list)
    evidence: list[EvidenceSchema] = Field(default_factory=list)

    @field_validator("schema_version")
    @classmethod
    def validate_version(cls, value: str) -> str:
        if value != "interview_evaluation.v1":
            raise ValueError("schema_version must be interview_evaluation.v1")
        return value

    @model_validator(mode="after")
    def validate_evidence_types(self):
        invalid = [item.type for item in self.evidence if item.type != EvidenceTypeEnum.interview]
        if invalid:
            raise ValueError("interview_evaluation.v1 evidence.type must be interview")
        return self
