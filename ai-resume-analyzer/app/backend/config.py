"""Application settings, env-driven via pydantic-settings."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "AI Resume Analyzer"
    api_v1_prefix: str = "/api/v1"
    cors_origins: list[str] = ["http://localhost:8501"]

    max_upload_mb: int = 10
    max_pdf_pages: int = 100
    parse_timeout_seconds: float = 15.0

    log_level: str = "INFO"

    anthropic_api_key: str = ""
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    database_url: str = ""

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
