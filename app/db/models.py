"""SQLAlchemy ORM models for the admin management system.

Defines 7 tables:
- schemes: Configuration for YiDa-to-Kingdee data sync rules
- scheme_steps: Multi-step chain configuration per scheme
- kingdee_field_catalog: Catalog of Kingdee purchase order fields
- sync_logs: Audit trail of every sync operation
- admin_users: Admin panel user accounts
- idempotency_records: Deduplication cache for replay-safe requests
- alert_config: Singleton DingTalk webhook alert settings
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy import JSON
from sqlalchemy.orm import relationship

from app.db.base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Scheme(Base):
    """A sync scheme defines how YiDa form data maps to a Kingdee API call.

    Scheme stores YiDa configuration only. Kingdee config lives in SchemeStep.
    """

    __tablename__ = "schemes"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(100), nullable=False)
    description = Column(Text, default="")
    is_active = Column(Boolean, default=True)

    # YiDa configuration
    yida_app_type = Column(String(100), nullable=False)
    yida_form_uuid = Column(String(200), nullable=False)
    yida_system_token = Column(String(200), nullable=False)
    yida_user_id = Column(String(100), nullable=False)

    # Subform / entry identification
    subform_component_id = Column(String(100), nullable=False)
    entry_id_yida_field = Column(String(100), default="")

    # Sub-table field groups for Kingdee APIs that use named sub-arrays
    # (e.g. supplier: entry_bank, entry_linkman, entry_groupstandard).
    # Schema: {"entry_bank": ["accountname", "bank_number", "bankaccount"], ...}
    # When present, fields listed here are removed from the header payload
    # and placed into the named sub-array as a single row.
    subtable_field_groups = Column(JSON, default=dict)

    # Field mappings (scheme-level, shared by all steps)
    field_mapping = Column(JSON, default=dict)          # {kingdee_field: yida_component_id}
    constant_fields = Column(JSON, default=dict)         # main table constant values
    entry_constant_fields = Column(JSON, default=dict)   # entry-level constant values
    entry_org_fields = Column(JSON, default=dict)        # entry org fields (auto-filled from org_number)

    # YiDa component definitions: stores form component metadata
    # as a JSON blob for dynamic field mapping in the UI.
    form_components = Column(JSON, default=dict)

    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    # Relationships
    sync_logs = relationship("SyncLog", back_populates="scheme", lazy="selectin")
    steps = relationship("SchemeStep", back_populates="scheme", lazy="selectin", cascade="all, delete-orphan")


class SyncLog(Base):
    """Audit log of every sync operation, per D-16."""

    __tablename__ = "sync_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    scheme_id = Column(
        String(36), ForeignKey("schemes.id"), nullable=False, index=True
    )
    status = Column(String(20), nullable=False, index=True)  # success / failed / error
    form_instance_ids = Column(Text)
    request_params = Column(JSON)
    kingdee_response = Column(JSON)
    error_message = Column(Text, default="")
    duration_ms = Column(Integer)
    idempotency_key = Column(String(64), index=True)
    is_replay = Column(Boolean, default=False)
    created_at = Column(DateTime, default=_utcnow, index=True)

    # Relationship
    scheme = relationship("Scheme", back_populates="sync_logs")


class AdminUser(Base):
    """Admin panel user account. Per D-09: default admin/admin on first run,
    must change password on first login."""

    __tablename__ = "admin_users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False)
    hashed_password = Column(String(200), nullable=False)
    must_change_password = Column(Boolean, default=True)
    created_at = Column(DateTime, default=_utcnow)


class IdempotencyRecord(Base):
    """Per ADV-04: deduplication cache keyed by SHA256 hash of
    schemeId + formInstanceIdList. 24h TTL for cleanup."""

    __tablename__ = "idempotency_records"

    id = Column(String(64), primary_key=True)  # SHA256 hash
    scheme_id = Column(String(36), nullable=False, index=True)
    response_data = Column(JSON)
    created_at = Column(DateTime, default=_utcnow)
    expires_at = Column(DateTime, nullable=False, index=True)


class AlertConfig(Base):
    """Per D-18, D-19: singleton DingTalk webhook alert configuration.
    Only one row ever exists (id=1)."""

    __tablename__ = "alert_config"

    id = Column(Integer, primary_key=True, default=1)
    webhook_url = Column(String(500), default="")
    secret = Column(String(200), default="")
    aggregation_window_minutes = Column(Integer, default=5)
    enabled = Column(Boolean, default=False)
    updated_at = Column(DateTime, default=_utcnow)


class SchemeStep(Base):
    """Multi-step chain configuration per scheme.

    Per D-21, D-35: each scheme can have multiple steps defining a
    data flow chain (e.g. YiDa trigger -> Kingdee API -> YiDa writeback).
    Existing single-step schemes are auto-migrated to one-step entries.
    """

    __tablename__ = "scheme_steps"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    scheme_id = Column(String(36), ForeignKey("schemes.id"), nullable=False, index=True)
    step_order = Column(Integer, nullable=False, default=1)
    name = Column(String(100), default="")
    # Trigger type: "yida_trigger" | "kingdee_webhook" | "kingdee_query" | "yida_query"
    trigger_type = Column(String(50), nullable=False, default="yida_trigger")
    # Target type: "kingdee_api" | "yida_writeback"
    target_type = Column(String(50), nullable=False, default="kingdee_api")
    target_api_path = Column(String(200), default="")
    # Field mappings: {kingdee_field: yida_component_id}
    field_mapping = Column(JSON, default=dict)
    # Response fields to extract: {output_name: jsonpath_or_field}
    response_mapping = Column(JSON, default=dict)
    constant_fields = Column(JSON, default=dict)
    entry_constant_fields = Column(JSON, default=dict)    # D-19
    entry_org_fields = Column(JSON, default=dict)         # D-20
    extra_headers = Column(JSON, default=dict)             # D-21
    http_method = Column(String(10), default="POST")       # D-22
    retry_count = Column(Integer, default=3)
    timeout_seconds = Column(Integer, default=30)
    subform_component_id = Column(String(100), default="")
    entry_id_yida_field = Column(String(100), default="")
    # Webhook identifier configuration for multi-scheme routing
    webhook_identifier_field = Column(String(100), default="")    # e.g. "billno", "salorderno"
    webhook_identifier_aliases = Column(JSON, default=list)       # e.g. ["number", "FBillNo"]
    # Writeback field filter: list of Yida component IDs to include in writeback.
    # Empty/null = write all fields (backward compatible).
    writeback_fields = Column(JSON, default=list)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    scheme = relationship("Scheme", back_populates="steps")


class KingdeeFieldCatalog(Base):
    """Catalog of Kingdee purchase order fields with metadata.

    Per D-12, D-13: seeded from the hardcoded maps in transform.py,
    provides field metadata (label, type, required, constant, default)
    for the admin UI field mapping interface.
    """

    __tablename__ = "kingdee_field_catalog"

    id = Column(Integer, primary_key=True, autoincrement=True)
    field_name = Column(String(200), nullable=False, unique=True)
    label = Column(String(200), default="")
    category = Column(String(20), nullable=False)  # "header" or "entry"
    field_type = Column(String(50), default="String")  # String, Date, Decimal, Boolean
    is_required = Column(Boolean, default=False)
    is_constant = Column(Boolean, default=False)
    default_value = Column(String(200), default="")
    description = Column(Text, default="")


class WritebackRule(Base):
    """Per D-07, D-08: Independent writeback rule configuration.
    Not associated with Scheme/SchemeStep. Triggered by YiDa approval webhook."""

    __tablename__ = "writeback_rules"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(100), nullable=False)
    yida_app_type = Column(String(100), nullable=False)
    yida_form_uuid = Column(String(200), nullable=False)
    yida_system_token = Column(String(200), nullable=False)
    yida_user_id = Column(String(100), nullable=False)
    webhook_token = Column(String(36), nullable=False, unique=True, index=True)  # D-04: UUID v4
    field_mapping_json = Column(JSON, default=dict)  # D-05: {"fieldId": "固定值"}
    component_cache_json = Column(JSON, default=dict)  # for storing synced Yida components
    is_active = Column(Boolean, default=True)  # D-08: logical delete
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    # Relationship
    logs = relationship("WritebackLog", back_populates="rule", lazy="noload", cascade="all, delete-orphan")


class WritebackLog(Base):
    """Per D-09: Audit log for writeback operations."""

    __tablename__ = "writeback_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    rule_id = Column(String(36), ForeignKey("writeback_rules.id"), nullable=False, index=True)
    form_instance_id = Column(String(200), nullable=False)
    updated_fields = Column(JSON)
    api_response = Column(JSON)
    status = Column(String(20), nullable=False, index=True)  # success / failed / error
    triggered_at = Column(DateTime, default=_utcnow, index=True)

    # Relationship
    rule = relationship("WritebackRule", back_populates="logs")
