from fastapi import APIRouter, Depends

from app.auth.api_key import verify_api_key

router = APIRouter(
    prefix="/api",
    dependencies=[Depends(verify_api_key)],
    tags=["api"],
)


@router.post("/test")
async def test_endpoint():
    """Placeholder endpoint for API Key auth testing. Removed in Phase 3."""
    return {"status": "ok"}
