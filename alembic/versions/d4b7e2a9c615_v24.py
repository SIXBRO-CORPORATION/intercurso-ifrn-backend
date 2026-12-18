"""v24

Revision ID: d4b7e2a9c615
Revises: b8d3e1f60c52
Create Date: 2026-12-18 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d4b7e2a9c615"
down_revision: Union[str, Sequence[str], None] = "b8d3e1f60c52"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Regra de desempate do mata-mata por modalidade (UC004/UC015).

    As modalidades existentes ficam com PENALTIES, o comportamento anterior.
    """
    op.add_column(
        "modality_configurations",
        sa.Column("tiebreak_mode", sa.String(20), nullable=False, server_default="PENALTIES"),
    )
    op.add_column(
        "modality_configurations",
        sa.Column("overtime_duration_minutes", sa.Integer(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("modality_configurations", "overtime_duration_minutes")
    op.drop_column("modality_configurations", "tiebreak_mode")
