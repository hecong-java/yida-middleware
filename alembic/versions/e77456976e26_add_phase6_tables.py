"""add_phase6_tables

Revision ID: e77456976e26
Revises: ca54f4d15382
Create Date: 2026-04-27 09:12:57.012392

"""
import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e77456976e26'
down_revision: Union[str, None] = 'ca54f4d15382'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_migration_logger = logging.getLogger("alembic.e77456976e26")


# Seed data for kingdee_field_catalog, derived from transform.py hardcoded maps.
_HEADER_FIELDS = [
    {"field_name": "supplier_number", "label": "供应商编码", "field_type": "String", "is_required": True, "is_constant": False, "default_value": "", "description": ""},
    {"field_name": "biztime", "label": "订单日期", "field_type": "Date", "is_required": True, "is_constant": False, "default_value": "", "description": ""},
    {"field_name": "lyw8_mulcombofield", "label": "下单部门编码", "field_type": "String", "is_required": False, "is_constant": False, "default_value": "", "description": ""},
    {"field_name": "operator_operatornumber", "label": "采购专员编码", "field_type": "String", "is_required": False, "is_constant": False, "default_value": "", "description": ""},
    {"field_name": "paycondition_number", "label": "付款条件编码", "field_type": "String", "is_required": False, "is_constant": False, "default_value": "", "description": ""},
    {"field_name": "billno", "label": "采购单号", "field_type": "String", "is_required": False, "is_constant": False, "default_value": "", "description": ""},
    {"field_name": "trdbillno", "label": "来源单号", "field_type": "String", "is_required": False, "is_constant": False, "default_value": "", "description": ""},
    {"field_name": "org_number", "label": "采购组织编码", "field_type": "String", "is_required": True, "is_constant": True, "default_value": "hnnl8888", "description": ""},
    {"field_name": "billtype_number", "label": "单据类型编码", "field_type": "String", "is_required": True, "is_constant": True, "default_value": "pm_PurOrderBill_STD_BT_S", "description": ""},
    {"field_name": "biztype_number", "label": "业务类型编码", "field_type": "String", "is_required": True, "is_constant": True, "default_value": "110", "description": ""},
    {"field_name": "settlecurrency_number", "label": "结算币别", "field_type": "String", "is_required": True, "is_constant": True, "default_value": "CNY", "description": ""},
    {"field_name": "istax", "label": "是否含税", "field_type": "Boolean", "is_required": False, "is_constant": True, "default_value": "true", "description": ""},
    {"field_name": "paymode", "label": "付款方式", "field_type": "String", "is_required": True, "is_constant": True, "default_value": "CREDIT", "description": ""},
    {"field_name": "exratetable_number", "label": "汇率表编码", "field_type": "String", "is_required": True, "is_constant": True, "default_value": "ERT-01", "description": ""},
    {"field_name": "exchangerate", "label": "汇率", "field_type": "String", "is_required": True, "is_constant": True, "default_value": "1", "description": ""},
]

_ENTRY_FIELDS = [
    {"field_name": "material_number", "label": "物料编码", "field_type": "String", "is_required": True, "is_constant": False, "default_value": "", "description": ""},
    {"field_name": "qty", "label": "数量", "field_type": "Decimal", "is_required": True, "is_constant": False, "default_value": "", "description": ""},
    {"field_name": "unit_number", "label": "采购单位编码", "field_type": "String", "is_required": True, "is_constant": False, "default_value": "", "description": ""},
    {"field_name": "priceandtax", "label": "含税单价", "field_type": "Decimal", "is_required": False, "is_constant": False, "default_value": "", "description": ""},
    {"field_name": "warehouse_number", "label": "仓库编码", "field_type": "String", "is_required": False, "is_constant": False, "default_value": "", "description": ""},
    {"field_name": "taxrateid_number", "label": "税率编码", "field_type": "String", "is_required": False, "is_constant": False, "default_value": "", "description": ""},
    {"field_name": "ownertype", "label": "货主类型", "field_type": "String", "is_required": True, "is_constant": True, "default_value": "bos_org", "description": ""},
    {"field_name": "linetype_number", "label": "行类型编码", "field_type": "String", "is_required": True, "is_constant": True, "default_value": "010", "description": ""},
    {"field_name": "discounttype", "label": "折扣方式", "field_type": "String", "is_required": True, "is_constant": True, "default_value": "NULL", "description": ""},
    {"field_name": "entryreqorg_number", "label": "需求组织编码", "field_type": "String", "is_required": True, "is_constant": False, "default_value": "", "description": ""},
    {"field_name": "entryrecorg_number", "label": "收料组织编码", "field_type": "String", "is_required": True, "is_constant": False, "default_value": "", "description": ""},
    {"field_name": "entrysettleorg_number", "label": "结算组织编码", "field_type": "String", "is_required": True, "is_constant": False, "default_value": "", "description": ""},
    {"field_name": "owner_number", "label": "货主编码", "field_type": "String", "is_required": True, "is_constant": False, "default_value": "", "description": ""},
    {"field_name": "deliverdate", "label": "交货日期", "field_type": "Date", "is_required": True, "is_constant": False, "default_value": "", "description": ""},
]


def upgrade() -> None:
    # --- Schema changes (autogenerated) ---
    op.create_table('kingdee_field_catalog',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('field_name', sa.String(length=200), nullable=False),
    sa.Column('label', sa.String(length=200), nullable=True),
    sa.Column('category', sa.String(length=20), nullable=False),
    sa.Column('field_type', sa.String(length=50), nullable=True),
    sa.Column('is_required', sa.Boolean(), nullable=True),
    sa.Column('is_constant', sa.Boolean(), nullable=True),
    sa.Column('default_value', sa.String(length=200), nullable=True),
    sa.Column('description', sa.Text(), nullable=True),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('field_name')
    )
    op.create_table('scheme_steps',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('scheme_id', sa.String(length=36), nullable=False),
    sa.Column('step_order', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=100), nullable=True),
    sa.Column('trigger_type', sa.String(length=50), nullable=False),
    sa.Column('target_type', sa.String(length=50), nullable=False),
    sa.Column('target_api_path', sa.String(length=200), nullable=True),
    sa.Column('field_mapping', sa.JSON(), nullable=True),
    sa.Column('response_mapping', sa.JSON(), nullable=True),
    sa.Column('constant_fields', sa.JSON(), nullable=True),
    sa.Column('retry_count', sa.Integer(), nullable=True),
    sa.Column('timeout_seconds', sa.Integer(), nullable=True),
    sa.Column('subform_component_id', sa.String(length=100), nullable=True),
    sa.Column('entry_id_yida_field', sa.String(length=100), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['scheme_id'], ['schemes.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_scheme_steps_scheme_id'), 'scheme_steps', ['scheme_id'], unique=False)
    op.add_column('schemes', sa.Column('form_components', sa.JSON(), nullable=True, server_default='{}'))

    # --- Seed data: kingdee_field_catalog ---
    # Per D-12, D-13: populate field catalog from transform.py hardcoded maps.
    catalog_table = sa.table(
        'kingdee_field_catalog',
        sa.column('field_name', sa.String),
        sa.column('label', sa.String),
        sa.column('category', sa.String),
        sa.column('field_type', sa.String),
        sa.column('is_required', sa.Boolean),
        sa.column('is_constant', sa.Boolean),
        sa.column('default_value', sa.String),
        sa.column('description', sa.Text),
    )

    header_rows = [
        {"category": "header", **f} for f in _HEADER_FIELDS
    ]
    entry_rows = [
        {"category": "entry", **f} for f in _ENTRY_FIELDS
    ]
    op.bulk_insert(catalog_table, header_rows + entry_rows)

    # --- Auto-migration: convert existing single-step schemes to scheme_steps ---
    # Per D-36, D-37: for each existing scheme, create a one-step entry
    # combining header_mapping + entry_mapping into a single field_mapping.
    conn = op.get_bind()
    schemes = conn.execute(sa.text(
        "SELECT id, header_mapping, entry_mapping, constant_fields, "
        "entry_constant_fields, entry_org_fields, subform_component_id, "
        "entry_id_yida_field, kingdee_api_path FROM schemes"
    )).fetchall()

    now = datetime.now(timezone.utc).isoformat()
    for scheme in schemes:
        # Merge header_mapping + entry_mapping into combined field_mapping
        combined_mapping = {}
        if scheme.header_mapping:
            combined_mapping.update(scheme.header_mapping)
        if scheme.entry_mapping:
            # Check for key collisions before merging
            if isinstance(scheme.header_mapping, dict) and isinstance(scheme.entry_mapping, dict):
                collisions = set(scheme.header_mapping.keys()) & set(scheme.entry_mapping.keys())
                for key in collisions:
                    _migration_logger.warning(
                        "mapping_key_collision scheme=%s key=%s: entry value will overwrite header value",
                        scheme.id, key,
                    )
            combined_mapping.update(scheme.entry_mapping)

        # Merge constant fields from header and entry levels
        merged_constants = {}
        if scheme.constant_fields:
            merged_constants.update(scheme.constant_fields)
        if scheme.entry_constant_fields:
            merged_constants.update(scheme.entry_constant_fields)
        # Copy entry org fields using org_number value from constant_fields
        if scheme.entry_org_fields:
            org_val = (scheme.constant_fields or {}).get("org_number", "")
            for f in scheme.entry_org_fields:
                merged_constants[f] = org_val

        conn.execute(sa.text(
            "INSERT INTO scheme_steps "
            "(id, scheme_id, step_order, name, trigger_type, target_type, "
            "target_api_path, field_mapping, response_mapping, constant_fields, "
            "retry_count, timeout_seconds, subform_component_id, entry_id_yida_field, "
            "created_at, updated_at) "
            "VALUES (:id, :scheme_id, 1, '默认步骤', 'yida_trigger', 'kingdee_api', "
            ":api_path, :field_mapping, '{}', :constants, 3, 30, :subform_id, "
            ":entry_id_field, :now, :now)"
        ), {
            "id": str(uuid.uuid4()),
            "scheme_id": scheme.id,
            "api_path": scheme.kingdee_api_path or "pm/pm_purorderbill/add",
            "field_mapping": json.dumps(combined_mapping),
            "constants": json.dumps(merged_constants),
            "subform_id": scheme.subform_component_id or "",
            "entry_id_field": scheme.entry_id_yida_field or "",
            "now": now,
        })


def downgrade() -> None:
    op.drop_column('schemes', 'form_components')
    op.drop_index(op.f('ix_scheme_steps_scheme_id'), table_name='scheme_steps')
    op.drop_table('scheme_steps')
    op.drop_table('kingdee_field_catalog')
