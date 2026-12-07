from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ProfileSkillOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    skill: str
    category: str
    status: str
    source: str
    evidence_level: str
    confidence: float
    match_type: str


class AnalyzeResult(BaseModel):
    extractor_version: str
    found: int
    new: int
    updated: int
    kept_user_choice: int
    skills: list[ProfileSkillOut]


class SkillStatusUpdate(BaseModel):
    status: Literal["confirmed", "rejected"]


class ManualSkillIn(BaseModel):
    skill: str = Field(min_length=1, max_length=100)


class SkillSearchItem(BaseModel):
    name: str
    category: str
