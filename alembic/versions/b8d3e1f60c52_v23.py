"""v23

Revision ID: b8d3e1f60c52
Revises: a7f2c9d41b30
Create Date: 2026-12-18 00:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b8d3e1f60c52"
down_revision: Union[str, Sequence[str], None] = "a7f2c9d41b30"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Quem viu cada partida, base da retrospectiva."""
    op.create_table(
        "match_views",
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("modified_at", sa.DateTime(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("user_id", sa.UUID(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("match_id", sa.UUID(), sa.ForeignKey("matches.id", ondelete="CASCADE"), nullable=False),
        sa.UniqueConstraint("user_id", "match_id", name="uq_match_views_user_match"),
    )
    op.create_index("ix_match_views_user_id", "match_views", ["user_id"])
    op.create_index("ix_match_views_match_id", "match_views", ["match_id"])


def downgrade() -> None:
    op.drop_table("match_views")
