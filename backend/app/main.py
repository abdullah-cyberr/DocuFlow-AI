from fastapi import FastAPI

from app.api.v1.router import api_router

app = FastAPI(
    title="DocuFlow AI",
    description=(
        "AI-powered document generation and "
        "workflow automation platform."
    ),
    version="0.1.0",
)

app.include_router(api_router)