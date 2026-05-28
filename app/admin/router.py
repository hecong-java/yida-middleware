"""Admin API router combining all sub-routers under /admin/api prefix.

Login route is public; all other routes require JWT authentication
via verify_admin_token dependency on individual endpoints.
"""

from fastapi import APIRouter

from app.admin.alerts import alerts_router
from app.admin.auth import auth_router
from app.admin.dashboard import dashboard_router
from app.admin.schemes import schemes_router
from app.admin.sync_logs import logs_router
from app.admin.writeback_rules import writeback_rules_router

admin_router = APIRouter(prefix="/admin/api")

# Login route -- no auth required
admin_router.include_router(auth_router, tags=["auth"])

# All other routes -- auth required via dependency on individual endpoints
admin_router.include_router(schemes_router, tags=["schemes"])
admin_router.include_router(logs_router, tags=["logs"])
admin_router.include_router(dashboard_router, tags=["dashboard"])
admin_router.include_router(alerts_router, tags=["alerts"])
admin_router.include_router(writeback_rules_router, tags=["writeback-rules"])
