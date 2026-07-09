"""Shared API response models.

These are the *envelope* shapes the API is contractually allowed to return.
Domain models (MTORow, MTOResult, ...) arrive in later milestones; keeping the
error and health envelopes here from day one lets the global exception handler
and the routes reference a single definition.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    """The one and only error shape the API returns.

    The frontend can rely on this envelope for *every* non-2xx response.
    """

    code: str = Field(description="Stable, machine-readable error code.")
    message: str = Field(description="Human-readable, safe-to-display message.")
    detail: str | None = Field(
        default=None, description="Optional additional context for debugging."
    )


class HealthResponse(BaseModel):
    """Liveness/readiness payload for the health endpoint."""

    status: str = Field(description="Overall service status, e.g. 'ok'.")
    environment: str = Field(description="Active environment, e.g. 'development'.")
    mock_mode: bool = Field(
        description="True when no AI key is configured and mock extraction is used."
    )
    version: str = Field(description="Application version.")
