"""
Pydantic schemas for Jobs.
"""
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from matchiq.db.models import JobStatus


class JobCreate(BaseModel):
    dataset_a_id: str
    dataset_b_id: str
    mapping_config: dict[str, Any]
    model_id: str | None = None


class JobResponse(BaseModel):
    id: str
    dataset_a_id: str
    dataset_b_id: str
    status: JobStatus
    stage: str
    progress: float
    error: str | None = None
    stats: Any | None = None
    created_at: datetime
    completed_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class MatchPairResponse(BaseModel):
    id: str
    job_id: str
    record_a_id: str
    record_b_id: str
    probability: float
    decision: str
    features: dict[str, Any] | None = None
    record_a_data: dict[str, Any] | None = None
    record_b_data: dict[str, Any] | None = None

    model_config = ConfigDict(from_attributes=True)


class ReviewCreate(BaseModel):
    label: Literal["MATCH", "NON_MATCH"]


class ConfidenceBin(BaseModel):
    bin: str
    min: float
    max: float
    count: int


class JobAnalyticsResponse(BaseModel):
    job_id: str
    total_candidates: int
    auto_matches: int
    reviews_needed: int
    non_matches: int
    reviewed_count: int
    processing_time_s: float | None = None
    mean_confidence: float
    confidence_histogram: list[ConfidenceBin]
