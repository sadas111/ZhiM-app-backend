"""add practice tables

Revision ID: f3f92205c37c
Revises: 346f2dc49e65
Create Date: 2026-03-17 10:55:57.241407

"""
from typing import Optional, Sequence

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "f3f92205c37c"
down_revision = "346f2dc49e65"  # type: Optional[str]
branch_labels = None  # type: Optional[Sequence[str]]
depends_on = None  # type: Optional[Sequence[str]]


def upgrade() -> None:
    op.create_table(
        "questions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("q_id", sa.String(length=64), nullable=False),
        sa.Column("subject", sa.String(length=32), nullable=False),
        sa.Column("kp_id", sa.String(length=64), nullable=False),
        sa.Column("difficulty", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("qtype", sa.String(length=16), nullable=False, server_default="single"),
        sa.Column("stem", sa.Text(), nullable=False),
        sa.Column("options", sa.JSON(), nullable=True),
        sa.Column("answer", sa.Text(), nullable=True),
        sa.Column("analysis", sa.Text(), nullable=True),
        sa.Column("source", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
        ),
        sa.UniqueConstraint("q_id", name="uq_questions_q_id"),
    )
    op.create_index("ix_questions_q_id", "questions", ["q_id"], unique=True)
    op.create_index("ix_questions_subject", "questions", ["subject"], unique=False)
    op.create_index("ix_questions_kp_id", "questions", ["kp_id"], unique=False)
    op.create_index("ix_questions_difficulty", "questions", ["difficulty"], unique=False)
    op.create_index("ix_questions_qtype", "questions", ["qtype"], unique=False)

    op.create_table(
        "practice_attempts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("subject", sa.String(length=32), nullable=False),
        sa.Column("mode", sa.String(length=16), nullable=False, server_default="kp"),
        sa.Column("total", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("correct", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("accuracy", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_pa_user", "practice_attempts", ["user_id"], unique=False)
    op.create_index("ix_pa_subject", "practice_attempts", ["subject"], unique=False)

    op.create_table(
        "practice_attempt_items",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "attempt_id",
            sa.Integer(),
            sa.ForeignKey("practice_attempts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("q_id", sa.String(length=64), nullable=False),
        sa.Column("kp_id", sa.String(length=64), nullable=False),
        sa.Column("user_answer", sa.Text(), nullable=False),
        sa.Column("is_correct", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("cost_ms", sa.Integer(), nullable=True),
        sa.UniqueConstraint("attempt_id", "q_id", name="uq_attempt_q"),
    )
    op.create_index("ix_pai_attempt", "practice_attempt_items", ["attempt_id"], unique=False)
    op.create_index("ix_pai_q", "practice_attempt_items", ["q_id"], unique=False)
    op.create_index("ix_pai_kp", "practice_attempt_items", ["kp_id"], unique=False)

    op.create_table(
        "wrongbook_items",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("q_id", sa.String(length=64), nullable=False),
        sa.Column("kp_id", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="new"),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
        ),
        sa.UniqueConstraint("user_id", "q_id", name="uq_wrong_user_q"),
    )
    op.create_index("ix_wb_user", "wrongbook_items", ["user_id"], unique=False)
    op.create_index("ix_wb_q", "wrongbook_items", ["q_id"], unique=False)
    op.create_index("ix_wb_kp", "wrongbook_items", ["kp_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_wb_kp", table_name="wrongbook_items")
    op.drop_index("ix_wb_q", table_name="wrongbook_items")
    op.drop_index("ix_wb_user", table_name="wrongbook_items")
    op.drop_table("wrongbook_items")

    op.drop_index("ix_pai_kp", table_name="practice_attempt_items")
    op.drop_index("ix_pai_q", table_name="practice_attempt_items")
    op.drop_index("ix_pai_attempt", table_name="practice_attempt_items")
    op.drop_table("practice_attempt_items")

    op.drop_index("ix_pa_subject", table_name="practice_attempts")
    op.drop_index("ix_pa_user", table_name="practice_attempts")
    op.drop_table("practice_attempts")

    op.drop_index("ix_questions_qtype", table_name="questions")
    op.drop_index("ix_questions_difficulty", table_name="questions")
    op.drop_index("ix_questions_kp_id", table_name="questions")
    op.drop_index("ix_questions_subject", table_name="questions")
    op.drop_index("ix_questions_q_id", table_name="questions")
    op.drop_table("questions")
