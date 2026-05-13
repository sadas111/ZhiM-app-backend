"""add knowledge tables

Revision ID: 346f2dc49e65
Revises: 2c62e6e6e4fa
Create Date: 2026-03-17 10:52:44.344985

"""
from typing import Optional, Sequence

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "346f2dc49e65"
down_revision = "2c62e6e6e4fa"  # type: Optional[str]
branch_labels = None  # type: Optional[Sequence[str]]
depends_on = None  # type: Optional[Sequence[str]]


def upgrade() -> None:
    op.create_table(
        "knowledge_points",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("kp_id", sa.String(length=64), nullable=False),
        sa.Column("subject", sa.String(length=32), nullable=False),
        sa.Column("stage", sa.String(length=32), nullable=False),
        sa.Column("grade", sa.String(length=32), nullable=False),
        sa.Column("chapter", sa.String(length=64), nullable=False),
        sa.Column("section", sa.String(length=64), nullable=True),
        sa.Column("title", sa.String(length=128), nullable=False),
        sa.Column("importance", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("definition", sa.Text(), nullable=True),
        sa.Column("key_points", sa.Text(), nullable=True),
        sa.Column("pitfalls", sa.Text(), nullable=True),
        sa.Column("examples", sa.JSON(), nullable=True),
        sa.Column("extensions", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
        ),
        sa.UniqueConstraint("kp_id", name="uq_kp_kp_id"),
    )
    op.create_index("ix_kp_kp_id", "knowledge_points", ["kp_id"], unique=True)
    op.create_index("ix_kp_subject", "knowledge_points", ["subject"], unique=False)
    op.create_index("ix_kp_stage", "knowledge_points", ["stage"], unique=False)
    op.create_index("ix_kp_grade", "knowledge_points", ["grade"], unique=False)
    op.create_index("ix_kp_chapter", "knowledge_points", ["chapter"], unique=False)
    op.create_index("ix_kp_section", "knowledge_points", ["section"], unique=False)
    op.create_index("ix_kp_title", "knowledge_points", ["title"], unique=False)

    op.create_table(
        "knowledge_edges",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("from_kp_id", sa.String(length=64), nullable=False),
        sa.Column("to_kp_id", sa.String(length=64), nullable=False),
        sa.Column("edge_type", sa.String(length=24), nullable=False, server_default="parent"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("from_kp_id", "to_kp_id", "edge_type", name="uq_knowledge_edge"),
    )
    op.create_index("ix_ke_from", "knowledge_edges", ["from_kp_id"], unique=False)
    op.create_index("ix_ke_to", "knowledge_edges", ["to_kp_id"], unique=False)

    op.create_table(
        "knowledge_favorites",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kp_id", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("user_id", "kp_id", name="uq_fav_user_kp"),
    )
    op.create_index("ix_kf_user", "knowledge_favorites", ["user_id"], unique=False)
    op.create_index("ix_kf_kp", "knowledge_favorites", ["kp_id"], unique=False)

    op.create_table(
        "knowledge_notes",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kp_id", sa.String(length=64), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
        ),
        sa.UniqueConstraint("user_id", "kp_id", name="uq_note_user_kp"),
    )
    op.create_index("ix_kn_user", "knowledge_notes", ["user_id"], unique=False)
    op.create_index("ix_kn_kp", "knowledge_notes", ["kp_id"], unique=False)

    op.create_table(
        "knowledge_search_history",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("q", sa.String(length=255), nullable=False),
        sa.Column("subject", sa.String(length=32), nullable=True),
        sa.Column("stage", sa.String(length=32), nullable=True),
        sa.Column("grade", sa.String(length=32), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_ksh_user", "knowledge_search_history", ["user_id"], unique=False)
    op.create_index("ix_ksh_q", "knowledge_search_history", ["q"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_ksh_q", table_name="knowledge_search_history")
    op.drop_index("ix_ksh_user", table_name="knowledge_search_history")
    op.drop_table("knowledge_search_history")

    op.drop_index("ix_kn_kp", table_name="knowledge_notes")
    op.drop_index("ix_kn_user", table_name="knowledge_notes")
    op.drop_table("knowledge_notes")

    op.drop_index("ix_kf_kp", table_name="knowledge_favorites")
    op.drop_index("ix_kf_user", table_name="knowledge_favorites")
    op.drop_table("knowledge_favorites")

    op.drop_index("ix_ke_to", table_name="knowledge_edges")
    op.drop_index("ix_ke_from", table_name="knowledge_edges")
    op.drop_table("knowledge_edges")

    op.drop_index("ix_kp_title", table_name="knowledge_points")
    op.drop_index("ix_kp_section", table_name="knowledge_points")
    op.drop_index("ix_kp_chapter", table_name="knowledge_points")
    op.drop_index("ix_kp_grade", table_name="knowledge_points")
    op.drop_index("ix_kp_stage", table_name="knowledge_points")
    op.drop_index("ix_kp_subject", table_name="knowledge_points")
    op.drop_index("ix_kp_kp_id", table_name="knowledge_points")
    op.drop_table("knowledge_points")
