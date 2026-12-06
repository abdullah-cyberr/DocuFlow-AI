from fastapi import APIRouter

router = APIRouter(tags=["General"])


@router.get("/")
async def root() -> dict[str, str]:
    """Return basic application information."""
    return {
        "application": "DocuFlow AI",
        "version": "0.1.0",
        "status": "running",
    }