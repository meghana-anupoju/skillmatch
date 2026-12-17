"""Application settings, read from environment variables (never hardcode secrets)."""
from functools import lru_cache

from pydantic import Field, model_validator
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
    # Development-only test login. Off by default and refused outside ENVIRONMENT=development.
    dev_login_enabled: bool = False
    # Resume intake limits
    upload_dir: str = "./uploads"
    max_upload_bytes: int = 5 * 1024 * 1024
    max_resume_chars: int = 50_000
    min_resume_chars: int = 50
    max_pdf_pages: int = 15
    max_resumes_per_user: int = 10
    # Skill verification
    verification_allow_unreviewed: bool = False  # production must keep this False
    verification_questions: int = 5
    verification_pass_correct: int = 4
    verification_minutes: int = 10
    verification_cooldown_hours: int = 24
    verification_grace_seconds: int = 20

    @model_validator(mode="after")
    def _no_dev_login_in_production(self):
        if self.dev_login_enabled and self.environment != "development":
            raise ValueError("DEV_LOGIN_ENABLED is only allowed when ENVIRONMENT=development")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
