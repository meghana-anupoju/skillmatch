from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class RoadmapRequest(BaseModel):
    hours_per_week: int = Field(default=6, ge=1, le=40)


class StepOut(BaseModel):
    id: int
    order: int
    week: int
    skill: str
    step_type: str
    title: str
    url: str | None
    est_hours: int
    description: str
    reviewed: bool
    status: str


class SkillPlanOut(BaseModel):
    skill: str
    gap_type: str
    importance: str
    gain_if_project_backed: int
    gain_if_verified: int
    covered: bool


class Progress(BaseModel):
    done: int
    total: int
    percent: int


class RoadmapOut(BaseModel):
    id: int
    match_id: int
    target_name: str
    hours_per_week: int
    total_hours: int
    total_weeks: int
    progress: Progress
    steps: list[StepOut]
    skills: list[SkillPlanOut]
    uncovered: list[str]
    verify_only: list[str]
    note: str
    created_at: datetime


class StepStatusUpdate(BaseModel):
    status: Literal["todo", "in_progress", "done"]


class ResourceOut(BaseModel):
    skill: str
    kind: str
    est_hours: int
    title: str
    url: str | None
    description: str
    reviewed: bool
