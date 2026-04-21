from fastapi import FastAPI
from app.core.config import settings
from app.routers import health

# Middleware will be registered here after logging module is created

app = FastAPI(
    title="YiDa-Kingdee Middleware",
    docs_url="/docs",
    redoc_url=None,
)

app.include_router(health.router)
