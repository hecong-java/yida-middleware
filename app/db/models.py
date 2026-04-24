"""SQLAlchemy ORM models for the admin management system.

Defines 5 tables:
- schemes: Configuration for YiDa-to-Kingdee data sync rules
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
    return datetime.now(timezone.utc)


class Scheme(Base):
    """A sync scheme defines how YiDa form data maps to a Kingdee API call.

    Per D-14: centralized scheme model combining basic info, YiDa config,
    Kingdee config, and field mappings (header + entry + subform).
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

    # Kingdee configuration
    kingdee_api_path = Column(String(200), default="pm/pm_purorderbill/add")
    org_number = Column(String(50), nullable=False)

    # Field mappings: kingdee_field -> yida_component_id
    header_mapping = Column(JSON, nullable=False)
    entry_mapping = Column(JSON, nullable=False)

    # Constant fields injected into every request
    constant_fields = Column(JSON, default=dict)
    entry_constant_fields = Column(JSON, default=dict)

    # Entry fields that copy the header org_number value
    entry_org_fields = Column(JSON, default=list)

    # Subform / entry identification
    subform_component_id = Column(String(100), nullable=False)
    entry_id_yida_field = Column(String(100), default="")

    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    # Relationship
    sync_logs = relationship("SyncLog", back_populates="scheme", lazy="selectin")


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
