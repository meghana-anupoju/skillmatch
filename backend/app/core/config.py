"""Application settings, read from environment variables (never hardcode secrets)."""
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "SkillMatch API"
    environment: str = "development"
    database_url: str = "sqlite:///./skillmatch.db"
    # Required: no default, so the app refuses to start without a real secret.
    jwt_secret: str = Field(min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 60
    # Needed only for live Google sign-in; tests use a mocked verifier.
    google_client_id: str = ""
    cors_origins: str = "http://localhost:5173"


@lru_cache
def get_settings() -> Settings:
    return Settings()
