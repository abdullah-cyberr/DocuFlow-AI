
from fastapi import APIRouter

from app.api.v1.endpoints import (
    ai,
    auth,
    documents,
    health,
    root,
)
from app.core.config import get_settings


api_router = APIRouter()

api_router.include_router(root.router)
api_router.include_router(health.router)

api_router.include_router(
    auth.router,
    prefix=get_settings().api_v1_prefix,
)

api_router.include_router(
    documents.router,
    prefix=get_settings().api_v1_prefix,
)

api_router.include_router(
    ai.router,
    prefix=get_settings().api_v1_prefix,
)
