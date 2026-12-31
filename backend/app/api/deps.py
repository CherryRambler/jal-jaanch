"""Shared dependencies that endpoints ask for with Depends(...)."""
from fastapi import Depends

from app.config import Settings, get_settings
from app.taskpack.loader import load_taskpack_cached
from app.taskpack.models import TaskPack


def get_taskpack(settings: Settings = Depends(get_settings)) -> TaskPack:
    """The task pack the server is configured to use."""
    return load_taskpack_cached(str(settings.taskpack_dir))