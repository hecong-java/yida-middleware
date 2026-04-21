from fastapi import FastAPI

from app.core.config import settings
from app.core.logging import RequestLoggingMiddleware, setup_logging
from app.routers import api, health

# Initialize logging before creating app (per D-08, D-10)
setup_logging(settings.LOG_LEVEL, settings.LOG_DIR)

app = FastAPI(
    title="YiDa-Kingdee Middleware",
    docs_url="/docs",
    redoc_url=None,
)

# Register middleware (outermost: request logging per D-10)
app.add_middleware(RequestLoggingMiddleware)

# Register routers
app.include_router(health.router)
app.include_router(api.router)
