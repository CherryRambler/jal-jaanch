"""Health check: a tiny endpoint that proves the server is running."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.config import Settings, get_settings

router = APIRouter(tags=["system"])


class HealthResponse(BaseModel):
    """The exact shape of the /health reply."""

    status: str
    app: str
    version: str
    environment: str
    server_time: datetime


@router.get("/health", response_model=HealthResponse)
def health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    return HealthResponse(
        status="ok",
        app=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        server_time=datetime.now(timezone.utc),
    )