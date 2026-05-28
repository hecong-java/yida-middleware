"""add_writeback_tables

Create writeback_rules and writeback_logs tables for Phase 8 yida-writeback-rules module.

Revision ID: d8a9c0e1f234
Revises: fcb7a7386877
Create Date: 2026-05-28 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd8a9c0e1f234'
down_revision: Union[str, None] = 'fcb7a7386877'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _table_exists(conn, table_name: str) -> bool:
    result = conn.execute(sa.text(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=:name"
    ), {"name": table_name}).fetchone()
    return result is not None


def _column_exists(conn, table_name: str, column_name: str) -> bool:
    result = conn.execute(sa.text(
        "SELECT COUNT(*) FROM pragma_table_info(:table) WHERE name=:col"
    ), {"table": table_name, "col": column_name}).scalar()
    return result > 0


def upgrade() -> None:
    conn = op.get_bind()

    # --- writeback_rules table ---
    if not _table_exists(conn, 'writeback_rules'):
        op.create_table('writeback_rules',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('name', sa.String(100), nullable=False),
            sa.Column('yida_app_type', sa.String(100), nullable=False),
            sa.Column('yida_form_uuid', sa.String(200), nullable=False),
            sa.Column('yida_system_token', sa.String(200), nullable=False),
            sa.Column('yida_user_id', sa.String(100), nullable=False),
            sa.Column('webhook_token', sa.String(36), nullable=False, unique=True),
            sa.Column('field_mapping_json', sa.JSON(), nullable=True),
            sa.Column('component_cache_json', sa.JSON(), nullable=True),
            sa.Column('is_active', sa.Boolean(), nullable=True, server_default='1'),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
        )
        op.create_index(op.f('ix_writeback_rules_webhook_token'), 'writeback_rules', ['webhook_token'], unique=True)

    # --- writeback_logs table ---
    if not _table_exists(conn, 'writeback_logs'):
        op.create_table('writeback_logs',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('rule_id', sa.String(36), nullable=False),
            sa.Column('form_instance_id', sa.String(200), nullable=False),
            sa.Column('updated_fields', sa.JSON(), nullable=True),
            sa.Column('api_response', sa.JSON(), nullable=True),
            sa.Column('status', sa.String(20), nullable=False),
            sa.Column('triggered_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['rule_id'], ['writeback_rules.id']),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index(op.f('ix_writeback_logs_rule_id'), 'writeback_logs', ['rule_id'], unique=False)
        op.create_index(op.f('ix_writeback_logs_status'), 'writeback_logs', ['status'], unique=False)
        op.create_index(op.f('ix_writeback_logs_triggered_at'), 'writeback_logs', ['triggered_at'], unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    if _table_exists(conn, 'writeback_logs'):
        op.drop_index(op.f('ix_writeback_logs_triggered_at'), table_name='writeback_logs')
        op.drop_index(op.f('ix_writeback_logs_status'), table_name='writeback_logs')
        op.drop_index(op.f('ix_writeback_logs_rule_id'), table_name='writeback_logs')
        op.drop_table('writeback_logs')
    if _table_exists(conn, 'writeback_rules'):
        op.drop_index(op.f('ix_writeback_rules_webhook_token'), table_name='writeback_rules')
        op.drop_table('writeback_rules')