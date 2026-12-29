from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ImportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sample_size: int | None = Field(default=500, ge=1, description="null imports every row")
    seed: int = 42
    run_key: str | None = Field(
        default=None, max_length=100,
        description="repeating a run_key returns the first import instead of a new one")


class ImportResponse(BaseModel):
    status: str
    campaign_id: str
    records_received: int
    records_valid: int
    records_rejected: int


class ScoredRecord(BaseModel):
    record_id: str
    priority_score: int
    segment: str
    reason_codes: list[str]


class ProcessResponse(BaseModel):
    status: str
    campaign_id: str
    records_processed: int
    segment_counts: dict[str, int]


class WorkflowRun(BaseModel):
    model_config = ConfigDict(extra="forbid")
    execution_id: str = Field(min_length=1, max_length=100)
    workflow: str = Field(min_length=1, max_length=100)
    campaign_id: str | None = None
    status: Literal["success", "failed"]
    detail: str | None = Field(default=None, max_length=2000)


class DraftSubmission(BaseModel):
    model_config = ConfigDict(extra="forbid")
    segment: str
    response: dict


class ApprovalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision: Literal["approved", "rejected"]
