"""Entry point for the Jal Jaanch backend.

Run it with:  uvicorn app.main:app --reload
"""
import logging

from fastapi import FastAPI

from app.api import health, taskpack
from app.config import get_settings
from app.taskpack.loader import load_taskpack_cached

logger = logging.getLogger("jal_jaanch")


def create_app() -> FastAPI:
    """Build the FastAPI application and attach every router."""
    settings = get_settings()

    # Fail fast: if the task pack is broken, refuse to start and say why,
    # instead of failing later in the middle of a tester's session.
    pack = load_taskpack_cached(str(settings.taskpack_dir))
    for warning in pack.warnings:
        logger.warning("Task pack: %s", warning)

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Backend for Jal Jaanch, the field water-testing copilot.",
    )
    app.include_router(health.router)
    app.include_router(taskpack.router)
    return app


app = create_app()