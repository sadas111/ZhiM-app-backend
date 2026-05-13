"""init users

Revision ID: 2c62e6e6e4fa
Revises: 
Create Date: 2026-03-17 10:49:58.271522

"""
from typing import Optional, Sequence

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "2c62e6e6e4fa"
down_revision = None  # type: Optional[str]
branch_labels = None  # type: Optional[Sequence[str]]
depends_on = None  # type: Optional[Sequence[str]]


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.String(length=32), nullable=False),
        sa.Column("account", sa.String(length=128), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("name", sa.String(length=64), nullable=True),
        sa.Column("stage", sa.String(length=32), nullable=True),
        sa.Column("grade", sa.String(length=32), nullable=True),
        sa.Column("role", sa.String(length=16), nullable=False, server_default="student"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
        ),
    )
    op.create_index("ix_users_user_id", "users", ["user_id"], unique=True)
    op.create_index("ix_users_account", "users", ["account"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_users_account", table_name="users")
    op.drop_index("ix_users_user_id", table_name="users")
    op.drop_table("users")
