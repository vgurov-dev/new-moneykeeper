"""auth_pre_sessions

Revision ID: dc1f54ed0875
Revises: de6fac61c955
Create Date: 2026-12-21 01:41:20.169144

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "dc1f54ed0875"
down_revision: str | Sequence[str] | None = "de6fac61c955"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "auth_pre_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash"),
    )
    with op.batch_alter_table("auth_pre_sessions", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_auth_pre_sessions_user_id"), ["user_id"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("auth_pre_sessions", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_auth_pre_sessions_user_id"))

    op.drop_table("auth_pre_sessions")
