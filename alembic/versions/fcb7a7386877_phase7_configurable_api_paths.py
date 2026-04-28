"""phase7: configurable kingdee api paths

Remove 7 Kingdee-related columns from schemes, add 4 new columns to scheme_steps.

Revision ID: fcb7a7386877
Revises: f9a12b34c567
Create Date: 2026-04-28 16:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'fcb7a7386877'
down_revision: Union[str, None] = 'f9a12b34c567'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Step 1 (D-39): Delete auto-migrated empty steps from Phase 6
    op.execute("DELETE FROM scheme_steps WHERE name = '' OR name IS NULL")

    # Step 2: Drop 7 Kingdee-related columns from schemes table
    with op.batch_alter_table('schemes', schema=None) as batch_op:
        batch_op.drop_column('kingdee_api_path')
        batch_op.drop_column('org_number')
        batch_op.drop_column('header_mapping')
        batch_op.drop_column('entry_mapping')
        batch_op.drop_column('constant_fields')
        batch_op.drop_column('entry_constant_fields')
        batch_op.drop_column('entry_org_fields')

    # Step 3: Add 4 new columns to scheme_steps table
    with op.batch_alter_table('scheme_steps', schema=None) as batch_op:
        batch_op.add_column(sa.Column('entry_constant_fields', sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column('entry_org_fields', sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column('extra_headers', sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column('http_method', sa.String(10), nullable=True))


def downgrade() -> None:
    # Reverse Step 3: Remove new columns from scheme_steps
    with op.batch_alter_table('scheme_steps', schema=None) as batch_op:
        batch_op.drop_column('http_method')
        batch_op.drop_column('extra_headers')
        batch_op.drop_column('entry_org_fields')
        batch_op.drop_column('entry_constant_fields')

    # Reverse Step 2: Re-add Kingdee columns to schemes
    with op.batch_alter_table('schemes', schema=None) as batch_op:
        batch_op.add_column(sa.Column('kingdee_api_path', sa.String(200), nullable=True))
        batch_op.add_column(sa.Column('org_number', sa.String(50), nullable=True))
        batch_op.add_column(sa.Column('header_mapping', sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column('entry_mapping', sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column('constant_fields', sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column('entry_constant_fields', sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column('entry_org_fields', sa.JSON(), nullable=True))
