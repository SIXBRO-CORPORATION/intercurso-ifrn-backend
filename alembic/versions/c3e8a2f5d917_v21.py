"""v21

Revision ID: c3e8a2f5d917
Revises: 877d64f735c4
Create Date: 2026-12-14 00:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'c3e8a2f5d917'
down_revision: Union[str, Sequence[str], None] = '877d64f735c4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema.

    Local da partida (quadra, ginásio), definido pelo monitor e mostrado no
    app desde a lista de jogos (Design v2, Fluxo 1).
    """
    op.add_column('matches', sa.Column('location', sa.String(length=60), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('matches', 'location')
