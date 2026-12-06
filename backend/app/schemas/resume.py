from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ResumeTextIn(BaseModel):
    text: str = Field(min_length=1, max_length=200_000)
    title: str = Field(default="Pasted resume", max_length=100)


class ResumeSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    source: str
    size_bytes: int
    created_at: datetime


class ResumeDetail(ResumeSummary):
    text: str
