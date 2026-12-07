from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    category: Mapped[str] = mapped_column(String(50))


class ProfileSkill(Base):
    """A skill on a user's profile. status: suggested | confirmed | rejected."""
    __tablename__ = "profile_skills"
    __table_args__ = (UniqueConstraint("user_id", "skill_id", name="uq_profile_skill"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id"))
    status: Mapped[str] = mapped_column(String(10), default="suggested")
    source: Mapped[str] = mapped_column(String(10), default="resume")  # resume | manual
    evidence_level: Mapped[str] = mapped_column(String(15), default="listed")  # listed | project_backed | verified
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    match_type: Mapped[str] = mapped_column(String(10), default="exact")  # exact | alias | fuzzy | manual
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)
