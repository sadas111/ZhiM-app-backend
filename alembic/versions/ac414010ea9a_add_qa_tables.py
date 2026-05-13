"""add qa tables

Revision ID: ac414010ea9a
Revises: f3f92205c37c
Create Date: 2026-03-17 10:57:25.211709

"""
from typing import Optional, Sequence

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "ac414010ea9a"
down_revision = "f3f92205c37c"  # type: Optional[str]
branch_labels = None  # type: Optional[Sequence[str]]
depends_on = None  # type: Optional[Sequence[str]]


def upgrade() -> None:
    op.create_table(
        "qa_sessions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=128), nullable=False, server_default="答疑"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_qas_user", "qa_sessions", ["user_id"], unique=False)

    op.create_table(
        "qa_messages",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("session_id", sa.Integer(), sa.ForeignKey("qa_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("citations", sa.JSON(), nullable=True),
        sa.Column("rating", sa.Integer(), nullable=True),
        sa.Column("feedback", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_qam_session", "qa_messages", ["session_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_qam_session", table_name="qa_messages")
    op.drop_table("qa_messages")

    op.drop_index("ix_qas_user", table_name="qa_sessions")
    op.drop_table("qa_sessions")
