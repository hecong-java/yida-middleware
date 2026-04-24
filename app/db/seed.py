"""Database initialization and seeding.

Creates all tables on first run and seeds:
- Default admin user (admin/admin) with must_change_password=True (per D-09)
- AlertConfig singleton (id=1, enabled=False)
"""

import structlog
from pathlib import Path
from passlib.context import CryptContext

from app.db.base import Base
from app.db.engine import async_engine, AsyncSessionLocal
from app.db.models import AdminUser, AlertConfig

logger = structlog.get_logger("app.db.seed")

# Password hashing context using bcrypt.
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


async def init_database() -> None:
    """Initialize the database: create tables and seed default data.

    Safe to call on every startup -- seeds are idempotent (checks before inserting).
    """
    # Ensure the data directory exists for SQLite.
    db_path = Path("data")
    db_path.mkdir(exist_ok=True)
    logger.info("database_init_start", data_dir=str(db_path.resolve()))

    # Create all tables from ORM metadata.
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("database_tables_created")

    # Seed default admin user if not exists.
    async with AsyncSessionLocal() as session:
        # Check for existing admin.
        from sqlalchemy import select

        result = await session.execute(
            select(AdminUser).where(AdminUser.username == "admin")
        )
        admin_user = result.scalar_one_or_none()

        if admin_user is None:
            admin_user = AdminUser(
                username="admin",
                hashed_password=pwd_context.hash("admin"),
                must_change_password=True,
            )
            session.add(admin_user)
            await session.commit()
            logger.info("database_seeded_admin", username="admin")
        else:
            logger.info("database_admin_already_exists", username="admin")

        # Seed AlertConfig singleton if not exists.
        result = await session.execute(
            select(AlertConfig).where(AlertConfig.id == 1)
        )
        alert_config = result.scalar_one_or_none()

        if alert_config is None:
            alert_config = AlertConfig(
                id=1,
                webhook_url="",
                secret="",
                aggregation_window_minutes=5,
                enabled=False,
            )
            session.add(alert_config)
            await session.commit()
            logger.info("database_seeded_alert_config")
        else:
            logger.info("database_alert_config_already_exists")

    logger.info("database_init_complete")
