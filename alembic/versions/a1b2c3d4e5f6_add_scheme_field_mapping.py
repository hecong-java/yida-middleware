"""Add field mapping columns to schemes table

Move field_mapping, constant_fields, entry_constant_fields, entry_org_fields
from scheme_steps to schemes (scheme-level config shared by all steps).

Also migrates existing step data up to the scheme level for the first step.

Revision ID: a1b2c3d4e5f6
Revises: fcb7a7386877
Create Date: 2026-04-29 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = 'fcb7a7386877'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add new JSON columns to schemes
    op.add_column('schemes', sa.Column('field_mapping', sa.JSON(), server_default='{}', nullable=True))
    op.add_column('schemes', sa.Column('constant_fields', sa.JSON(), server_default='{}', nullable=True))
    op.add_column('schemes', sa.Column('entry_constant_fields', sa.JSON(), server_default='{}', nullable=True))
    op.add_column('schemes', sa.Column('entry_org_fields', sa.JSON(), server_default='{}', nullable=True))

    # Migrate data: copy field mapping from first step of each scheme up to the scheme
    schemes = sa.table('schemes', sa.column('id'), sa.column('field_mapping'),
                       sa.column('constant_fields'), sa.column('entry_constant_fields'),
                       sa.column('entry_org_fields'))
    steps = sa.table('scheme_steps',
                     sa.column('scheme_id'),
                     sa.column('step_order'),
                     sa.column('field_mapping'),
                     sa.column('constant_fields'),
                     sa.column('entry_constant_fields'),
                     sa.column('entry_org_fields'))

    conn = op.get_bind()
    # For each scheme, copy the first step's field data to the scheme
    all_schemes = conn.execute(sa.select(schemes.c.id)).fetchall()
    for (scheme_id,) in all_schemes:
        first_step = conn.execute(
            sa.select(steps)
            .where(steps.c.scheme_id == scheme_id)
            .order_by(steps.c.step_order)
            .limit(1)
        ).fetchone()
        if first_step:
            conn.execute(
                sa.update(schemes)
                .where(schemes.c.id == scheme_id)
                .values(
                    field_mapping=first_step.field_mapping or {},
                    constant_fields=first_step.constant_fields or {},
                    entry_constant_fields=first_step.entry_constant_fields or {},
                    entry_org_fields=first_step.entry_org_fields or {},
                )
            )


def downgrade() -> None:
    op.drop_column('schemes', 'entry_org_fields')
    op.drop_column('schemes', 'entry_constant_fields')
    op.drop_column('schemes', 'constant_fields')
    op.drop_column('schemes', 'field_mapping')
