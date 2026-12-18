"""v22

Revision ID: a7f2c9d41b30
Revises: c3e8a2f5d917
Create Date: 2026-12-17 00:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a7f2c9d41b30"
down_revision: Union[str, Sequence[str], None] = "c3e8a2f5d917"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _base_columns():
    return (
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("modified_at", sa.DateTime(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False),
    )


def _user_column(**kwargs):
    return sa.Column("user_id", sa.UUID(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, **kwargs)


def upgrade() -> None:
    """Jogos e equipes seguidos e preferências de aviso no navegador."""
    op.create_table(
        "follows",
        *_base_columns(),
        _user_column(),
        sa.Column("target_type", sa.String(length=10), nullable=False),
        sa.Column("target_id", sa.UUID(), nullable=False),
        sa.Column("notify_start", sa.Boolean(), nullable=False),
        sa.Column("notify_score", sa.Boolean(), nullable=False),
        sa.Column("notify_result", sa.Boolean(), nullable=False),
        sa.UniqueConstraint("user_id", "target_type", "target_id", name="uq_follows_user_target"),
    )
    op.create_index("ix_follows_user_id", "follows", ["user_id"])
    op.create_index("ix_follows_target_id", "follows", ["target_id"])
    op.create_table(
        "notification_preferences",
        *_base_columns(),
        _user_column(unique=True),
        sa.Column("quiet_during_class", sa.Boolean(), nullable=False),
        sa.Column("team_updates", sa.Boolean(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("notification_preferences")
    op.drop_table("follows")
