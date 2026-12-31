"""Application settings.

Values come from environment variables (or a .env file) that start with JJ_.
If a variable is missing, the default written here is used.
"""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# The backend/ folder, worked out from this file's location (backend/app/config.py),
# so paths work no matter which folder you start the server from.
BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",      # read backend/.env if it exists
        env_prefix="JJ_",     # JJ_ENVIRONMENT fills `environment`
        extra="ignore",       # ignore unknown JJ_ variables instead of crashing
    )

    app_name: str = "Jal Jaanch API"
    app_version: str = "0.1.0"
    environment: str = "development"
    taskpack_dir: Path = BASE_DIR / "packs" / "demo"


@lru_cache
def get_settings() -> Settings:
    """Build the settings once and reuse them for every request."""
    return Settings()