"""add subtable_field_groups to schemes

Revision ID: a1b2c39de403
Revises: b2c3d4e5f6a7, e4f3a2b1c0d9
Create Date: 2026-06-10

Adds a `subtable_field_groups` JSON column (default {}) to `schemes` so
non-billentry Kingdee APIs (e.g. supplier with entry_bank, entry_linkman,
entry_groupstandard) can declare which Kingdee field names belong to
which named sub-array.

Also seeds the column for the existing supplier-sync scheme
(a41a596d-31c9-4718-9eab-8378b7b724d5) with the correct sub-table layout
matching the Kingdee bd_supplier add API.
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "a1b2c39de403"
down_revision = ("b2c3d4e5f6a7", "e4f3a2b1c0d9")
branch_labels = None
depends_on = None


SUPPLIER_SCHEME_ID = "a41a596d-31c9-4718-9eab-8378b7b724d5"

# Maps sub-table name -> list of Kingdee field names to move into that sub-array.
# The fields are removed from the header payload and placed into the
# named sub-array as a single row (since YiDa stores them flat in the main form).
SUPPLIER_SUBTABLE_GROUPS = {
    "entry_bank": [
        "bankaccount",      # 银行账号
        "accountname",      # 账户名称
        "bank_number",      # 开户银行编码 (from textField_m3sc0054)
    ],
    "entry_linkman": [
        "linkman",          # 联系人
        "bizpartner_phone", # 联系电话
    ],
    "entry_groupstandard": [
        "group_number",         # 供应商分类编码
        "group_name",           # 供应商分类名称 (associationFormField title)
        "standardid_number",    # 分类编码
        "standardid_name",      # 分类名称
    ],
}


def upgrade() -> None:
    op.add_column(
        "schemes",
        sa.Column("subtable_field_groups", sa.JSON(), nullable=True),
    )

    # Seed the failing supplier scheme with the correct sub-table layout.
    # Use parameter binding so the JSON string is stored as a real JSON value.
    import json as _json
    op.execute(
        sa.text(
            "UPDATE schemes SET subtable_field_groups = :groups "
            "WHERE id = :scheme_id"
        ).bindparams(
            groups=_json.dumps(SUPPLIER_SUBTABLE_GROUPS, ensure_ascii=False),
            scheme_id=SUPPLIER_SCHEME_ID,
        )
    )


def downgrade() -> None:
    op.drop_column("schemes", "subtable_field_groups")
