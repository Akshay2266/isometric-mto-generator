"""Top-level API router.

Aggregates every route module under the versioned prefix. Adding a new resource
means importing its router and calling ``include_router`` here exactly once —
``main.py`` never changes.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.routes import export, extract, health
from app.config.constants import API_V1_PREFIX

api_router = APIRouter(prefix=API_V1_PREFIX)
api_router.include_router(health.router)
api_router.include_router(extract.router)
api_router.include_router(export.router)
