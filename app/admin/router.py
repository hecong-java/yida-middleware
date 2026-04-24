"""Admin API router combining all sub-routers under /admin/api prefix.

Login route is public; all other routes require JWT authentication
via verify_admin_token dependency on individual endpoints.
"""

from fastapi import APIRouter

from app.admin.auth import auth_router
from app.admin.schemes import schemes_router

admin_router = APIRouter(prefix="/admin/api")

# Login route -- no auth required
admin_router.include_router(auth_router, tags=["auth"])

# Scheme routes -- auth required via dependency on individual endpoints
admin_router.include_router(schemes_router, tags=["schemes"])
