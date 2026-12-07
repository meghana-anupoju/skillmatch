from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, model_validator


class RoleOut(BaseModel):
    id: int
    name: str
    description: str
    is_template: bool
    note: str = "Template based on typical requirements. This is not a live job listing."
    required: list[str]
    preferred: list[str]


class MatchRequest(BaseModel):
    role_id: int | None = None
    job_description: str | None = Field(default=None, min_length=40, max_length=20_000)
    title: str = Field(default="Pasted job description", max_length=100)

    @model_validator(mode="after")
    def exactly_one_target(self):
        if (self.role_id is None) == (self.job_description is None):
            raise ValueError("Provide either role_id or job_description, not both and not neither")
        return self


class MatchSummary(BaseModel):
    id: int
    target_type: str
    target_name: str
    score: int
    formula_version: str
    created_at: datetime


class MatchOut(MatchSummary):
    is_template: bool
    explanation: dict[str, str]
    unconfirmed: list[str]
    breakdown: dict[str, Any]
