from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.logging import RequestLoggingMiddleware, setup_logging
from app.admin.router import admin_router
from app.routers import api, health

# Webhook support -- optional until reverse_transform is fully implemented
try:
    from app.routers import webhook
except ImportError:
    webhook = None

# Initialize logging before creating app (per D-08, D-10)
setup_logging(settings.LOG_LEVEL, settings.LOG_DIR)


@asynccontextmanager
async def lifespan(app):
    # Startup: initialize database (create tables, seed default admin)
    from app.db.seed import init_database
    await init_database()
    yield
    # Shutdown: cleanup (if needed)


app = FastAPI(
    title="YiDa-Kingdee Middleware",
    docs_url="/docs",
    redoc_url=None,
    lifespan=lifespan,
)

# Register middleware (outermost: request logging per D-10)
app.add_middleware(RequestLoggingMiddleware)


# --- Register API routes FIRST (order matters!) ---

# Health check
app.include_router(health.router)

# Admin API routes (before static files to avoid catch-all swallowing them)
app.include_router(admin_router)

# Existing YiDa-Kingdee sync API routes
app.include_router(api.router)

# Webhook route for Kingdee callbacks (optional -- requires reverse_transform)
if webhook is not None:
    app.include_router(webhook.webhook_router)

# YiDa writeback webhook (no API key auth, token-based auth in URL)
from app.routers.yida_writeback import writeback_router as yida_writeback_router
app.include_router(yida_writeback_router)


# --- Static files for React admin SPA (MUST be last) ---

FRONTEND_DIST = Path(__file__).parent / "frontend" / "dist"

if FRONTEND_DIST.is_dir():
    # Mount static assets (JS, CSS, images)
    app.mount(
        "/admin/assets",
        StaticFiles(directory=str(FRONTEND_DIST / "assets")),
        name="admin-assets",
    )

    # Catch-all route for SPA client-side routing
    @app.get("/admin/{path:path}")
    async def admin_spa(path: str):
        """Serve React SPA for all /admin/* routes."""
        file_path = FRONTEND_DIST / path
        if file_path.is_file():
            return FileResponse(file_path)
        return FileResponse(str(FRONTEND_DIST / "index.html"))

    # Root /admin/ route
    @app.get("/admin")
    async def admin_index():
        return FileResponse(str(FRONTEND_DIST / "index.html"))
