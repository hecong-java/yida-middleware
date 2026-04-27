"""add unique constraint on scheme_steps (scheme_id, step_order)

Revision ID: f9a12b34c567
Revises: e77456976e26
Create Date: 2026-04-27 12:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f9a12b34c567'
down_revision: Union[str, None] = 'e77456976e26'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_unique_constraint(
        'uq_scheme_steps_scheme_order',
        'scheme_steps',
        ['scheme_id', 'step_order'],
    )


def downgrade() -> None:
    op.drop_constraint(
        'uq_scheme_steps_scheme_order',
        'scheme_steps',
        type_='unique',
    )
