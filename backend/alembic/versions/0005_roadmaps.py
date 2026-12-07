"""roadmaps and roadmap_steps

Revision ID: 0005
Revises: 0004
"""
from alembic import op
import sqlalchemy as sa

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "roadmaps",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("match_id", sa.Integer, sa.ForeignKey("match_results.id"), nullable=False, unique=True),
        sa.Column("hours_per_week", sa.Integer, nullable=False),
        sa.Column("total_hours", sa.Integer, nullable=False),
        sa.Column("total_weeks", sa.Integer, nullable=False),
        sa.Column("plan_json", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_roadmaps_user_id", "roadmaps", ["user_id"])
    op.create_table(
        "roadmap_steps",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("roadmap_id", sa.Integer, sa.ForeignKey("roadmaps.id", ondelete="CASCADE"), nullable=False),
        sa.Column("order_index", sa.Integer, nullable=False),
        sa.Column("week", sa.Integer, nullable=False),
        sa.Column("skill", sa.String(100), nullable=False),
        sa.Column("step_type", sa.String(10), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("url", sa.String(500), nullable=True),
        sa.Column("est_hours", sa.Integer, nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("reviewed", sa.Boolean, nullable=False),
        sa.Column("status", sa.String(12), nullable=False),
    )
    op.create_index("ix_roadmap_steps_roadmap_id", "roadmap_steps", ["roadmap_id"])


def downgrade() -> None:
    op.drop_index("ix_roadmap_steps_roadmap_id", table_name="roadmap_steps")
    op.drop_table("roadmap_steps")
    op.drop_index("ix_roadmaps_user_id", table_name="roadmaps")
    op.drop_table("roadmaps")
