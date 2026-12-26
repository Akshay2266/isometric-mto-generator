"""Typed application settings, loaded from environment variables.

Uses ``pydantic-settings`` so that:
  * every value is parsed and validated at startup (fail fast, not mid-request);
  * types are explicit (no stringly-typed config scattered through the code);
  * a ``.env`` file is read automatically in local development.

The presence or absence of ``GEMINI_API_KEY`` is what selects the extraction
backend. No separate "MOCK=true" flag is required — the app fails *safe* into
mock mode when no key is configured.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration sourced from the environment."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- AI provider -------------------------------------------------------
    # Optional: when absent, the application runs in mock mode.
    gemini_api_key: str | None = Field(default=None, alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-2.5-flash", alias="GEMINI_MODEL")
    # Hard ceiling for a single Gemini request, in seconds.
    gemini_timeout_seconds: float = Field(
        default=60.0, alias="GEMINI_TIMEOUT_SECONDS", gt=0, le=300
    )
    # Force mock mode even when a key is present (useful for demos/tests).
    force_mock: bool = Field(default=False, alias="FORCE_MOCK")

    # --- Upload constraints ------------------------------------------------
    max_upload_size_mb: int = Field(default=20, alias="MAX_UPLOAD_SIZE_MB", ge=1, le=50)
    allowed_file_types: list[str] = Field(
        default=["image/png", "image/jpeg", "application/pdf"],
        alias="ALLOWED_FILE_TYPES",
    )
    # Longest edge (px) a normalized image is scaled down to. Large enough to
    # keep engineering-drawing detail legible; bounded so downstream AI payloads
    # stay reasonable. Aspect ratio is always preserved; images are never upscaled.
    max_image_dimension_px: int = Field(
        default=2200, alias="MAX_IMAGE_DIMENSION_PX", ge=512, le=8192
    )

    # --- Server / CORS -----------------------------------------------------
    environment: str = Field(default="development", alias="ENVIRONMENT")
    cors_allow_origins: list[str] = Field(
        default=["http://localhost:3000"],
        alias="CORS_ALLOW_ORIGINS",
    )
    # Optional regex for additional allowed origins (e.g. preview deployments).
    # Empty/unset means the regex is not used.
    cors_allow_origin_regex: str | None = Field(
        default=None, alias="CORS_ALLOW_ORIGIN_REGEX"
    )
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    @property
    def is_mock_mode(self) -> bool:
        """True when the mock extractor should be used.

        Mock mode is active when no API key is configured (fail-safe default)
        *or* when explicitly forced via ``FORCE_MOCK``.
        """
        return self.force_mock or not self.gemini_api_key

    @property
    def max_upload_size_bytes(self) -> int:
        """Upload limit expressed in bytes for direct size comparisons."""
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    """Return a cached ``Settings`` instance.

    Cached so the environment is parsed exactly once per process. FastAPI
    dependency-injects this, which also makes it trivial to override in tests.
    """
    return Settings()
