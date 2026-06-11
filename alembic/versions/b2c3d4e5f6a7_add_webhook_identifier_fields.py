"""add webhook_identifier_field, webhook_identifier_aliases, writeback_fields to scheme_steps

Per plan: configurable webhook identifier fields for multi-scheme routing.
Also adds writeback_fields for filtered writeback support.
Empty values fall back to legacy "billno" behavior.

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-04-30 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b2c3d4e5f6a7'
down_revision: Union[str, None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('scheme_steps', schema=None) as batch_op:
        batch_op.add_column(sa.Column(
            'webhook_identifier_field', sa.String(100), nullable=True,
        ))
        batch_op.add_column(sa.Column(
            'webhook_identifier_aliases', sa.JSON(), nullable=True,
        ))
        batch_op.add_column(sa.Column(
            'writeback_fields', sa.JSON(), nullable=True,
        ))


def downgrade() -> None:
    with op.batch_alter_table('scheme_steps', schema=None) as batch_op:
        batch_op.drop_column('writeback_fields')
        batch_op.drop_column('webhook_identifier_aliases')
        batch_op.drop_column('webhook_identifier_field')
