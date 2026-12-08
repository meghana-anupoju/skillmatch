"""verification attempts

Revision ID: 0006
Revises: 0005
"""
from alembic import op
import sqlalchemy as sa

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "verification_attempts",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("skill", sa.String(100), nullable=False),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("correct_count", sa.Integer, nullable=True),
        sa.Column("total", sa.Integer, nullable=False),
        sa.Column("questions_json", sa.Text, nullable=False),
        sa.Column("answers_json", sa.Text, nullable=True),
    )
    op.create_index("ix_verification_attempts_user_id", "verification_attempts", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_verification_attempts_user_id", table_name="verification_attempts")
    op.drop_table("verification_attempts")
