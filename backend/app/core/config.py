"""
Application configuration via Pydantic Settings.

All settings are loaded from environment variables (or .env file).
Use get_settings() to access config — it's cached with @lru_cache
so the .env is only read once.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App ───────────────────────────────────────────────────────────────────
    app_name: str = "Research Copilot"
    app_env: str = "development"
    debug: bool = True
    api_prefix: str = "/api/v1"

    # ── Database ──────────────────────────────────────────────────────────────
    database_url: str

    # ── LLM ──────────────────────────────────────────────────────────────────
    gemini_api_key: str = ""
    gemini_model: str = "gemini-1.5-flash"

    # ── Storage ───────────────────────────────────────────────────────────────
    upload_dir: str = "uploads"
    faiss_dir: str = "faiss_indices"
    max_upload_size_mb: int = 50

    # ── CORS ──────────────────────────────────────────────────────────────────
    # Store as a raw string so Pydantic doesn't try to JSON-decode a plain URL.
    cors_origins_raw: str = "http://localhost:3000"

    @property
    def cors_origins(self) -> list[str]:
        """Parse CORS_ORIGINS_RAW as a comma-separated list of origins."""
        return [o.strip() for o in self.cors_origins_raw.split(",") if o.strip()]

    # ── Computed properties ───────────────────────────────────────────────────
    @property
    def upload_path(self) -> Path:
        return Path(self.upload_dir)

    @property
    def faiss_path(self) -> Path:
        return Path(self.faiss_dir)

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache()
def get_settings() -> Settings:
    """Return cached application settings. Thread-safe."""
    return Settings()
