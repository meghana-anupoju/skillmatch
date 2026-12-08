from datetime import datetime

from pydantic import BaseModel, Field


class StartRequest(BaseModel):
    skill: str = Field(min_length=1, max_length=100)


class QuestionOut(BaseModel):
    number: int
    text: str
    code: str | None
    options: list[str]


class StartOut(BaseModel):
    attempt_id: int
    skill: str
    expires_at: datetime
    time_limit_minutes: int
    pass_correct: int
    questions: list[QuestionOut]


class AnswerIn(BaseModel):
    number: int = Field(ge=1, le=50)
    choice: int = Field(ge=0, le=3)


class SubmitRequest(BaseModel):
    answers: list[AnswerIn] = Field(max_length=50)


class ReviewItem(BaseModel):
    number: int
    your_answer: str | None
    correct_answer: str
    why: str


class ResultOut(BaseModel):
    attempt_id: int
    skill: str
    correct: int
    total: int
    passed: bool
    pass_correct: int
    review: list[ReviewItem]
    badge_earned: bool
    retry_after_seconds: int | None = None


class VerifiableSkillOut(BaseModel):
    skill: str
    total_questions: int
    reviewed_questions: int
    available: bool
    verified: bool
    retry_after_seconds: int | None


class BadgeOut(BaseModel):
    skill: str
    verified_at: datetime | None
