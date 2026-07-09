"""Centralised logging configuration.

Call :func:`configure_logging` once at startup. Everywhere else, obtain a
namespaced logger with the standard ``logging.getLogger(__name__)`` idiom so
log lines are attributable to the module that produced them.

We deliberately keep this simple (stdlib logging, single formatter). Structured
JSON logging is a future enhancement (see README roadmap) and can be swapped in
here without touching call sites.
"""

from __future__ import annotations

import logging

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"


def configure_logging(level: str = "INFO") -> None:
    """Configure the root logger.

    Args:
        level: Log level name (e.g. "INFO", "DEBUG"). Invalid names fall back
            to INFO rather than raising — logging setup must never crash boot.
    """
    resolved = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(level=resolved, format=_LOG_FORMAT)
