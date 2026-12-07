"""skills and profile_skills

Revision ID: 0003
Revises: 0002
"""
from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "skills",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("category", sa.String(50), nullable=False),
    )
    op.create_index("ix_skills_name", "skills", ["name"], unique=True)
    op.create_table(
        "profile_skills",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("skill_id", sa.Integer, sa.ForeignKey("skills.id"), nullable=False),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("source", sa.String(10), nullable=False),
        sa.Column("evidence_level", sa.String(15), nullable=False),
        sa.Column("confidence", sa.Float, nullable=False),
        sa.Column("match_type", sa.String(10), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "skill_id", name="uq_profile_skill"),
    )
    op.create_index("ix_profile_skills_user_id", "profile_skills", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_profile_skills_user_id", table_name="profile_skills")
    op.drop_table("profile_skills")
    op.drop_index("ix_skills_name", table_name="skills")
    op.drop_table("skills")
