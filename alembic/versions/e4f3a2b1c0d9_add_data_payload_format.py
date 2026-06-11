"""add data_payload_format to scheme_steps

Revision ID: e4f3a2b1c0d9
Revises: c9d8e7f6a5b4
Create Date: 2026-06-08

Adds a `data_payload_format` column (String(20), default "array") to
`scheme_steps`. When set to "object", the step executor wraps the payload
as {"data": {...}} instead of {"data": [...]}.
"""

from alembic import op
import sqlalchemy as sa

revision = "e4f3a2b1c0d9"
down_revision = "c9d8e7f6a5b4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "scheme_steps",
        sa.Column("data_payload_format", sa.String(20), server_default="array", nullable=True),
    )


def downgrade() -> None:
    op.drop_column("scheme_steps", "data_payload_format")
