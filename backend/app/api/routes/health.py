"""Health-check route.

A deliberately thin router: it validates nothing, does no business logic, and
simply reports service liveness plus the currently-selected extraction mode.
It also serves as the reference example of the dependency-injection pattern
(``Depends(get_settings)``) that every future route follows.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.config.constants import APP_VERSION
from app.config.settings import Settings, get_settings
from app.models.common import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="Service health check")
async def health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return service status and whether mock extraction is active."""
    return HealthResponse(
        status="ok",
        environment=settings.environment,
        mock_mode=settings.is_mock_mode,
        version=APP_VERSION,
    )
