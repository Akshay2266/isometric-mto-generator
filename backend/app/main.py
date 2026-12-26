"""FastAPI application factory.

``create_app`` assembles the application from its parts (logging, CORS,
exception handlers, routers). Using a factory — rather than a module-level
global — keeps the app configurable and lets tests construct an isolated
instance with overridden settings.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.config.constants import APP_DESCRIPTION, APP_NAME, APP_VERSION
from app.config.settings import get_settings
from app.core.handlers import register_exception_handlers
from app.core.logging import configure_logging


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    settings = get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(
        title=APP_NAME,
        version=APP_VERSION,
        description=APP_DESCRIPTION,
        docs_url="/docs",       # Swagger UI
        redoc_url="/redoc",     # ReDoc
    )

    # Cross-origin access for the Next.js frontend. Origins come from
    # configuration so each deployment (local, Render) allows only its own
    # frontend, never a wildcard in production.
    cors_options: dict[str, object] = {}
    if settings.cors_allow_origin_regex:
        cors_options["allow_origin_regex"] = settings.cors_allow_origin_regex
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allow_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        **cors_options,
    )

    register_exception_handlers(app)
    app.include_router(api_router)
    return app


# ASGI entrypoint referenced by `uvicorn app.main:app`.
app = create_app()
