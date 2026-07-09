"""Temporary storage for uploads.

Although the pipeline works primarily in memory, some workflows (and future
tools) need a real file path. This service provides one *safely*:

  * unique, unpredictable filenames (uuid4) → no collisions, no path guessing;
  * a dedicated sub-directory under the OS temp dir;
  * a context manager so the file is **always** removed — on success *and* on
    failure — without every caller remembering to clean up.

Disk writes are the only place this subsystem touches the filesystem, so all the
related failure modes (permission denied, disk full) are contained here and
translated into :class:`FileProcessingError`.
"""

from __future__ import annotations

import logging
import tempfile
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from app.config.constants import TEMP_UPLOAD_DIRNAME
from app.core.exceptions import FileProcessingError

logger = logging.getLogger(__name__)


class TempStorage:
    """Manages short-lived temporary files for uploads."""

    def __init__(self) -> None:
        # One dedicated directory keeps stray uploads isolated and easy to purge.
        self._base_dir = Path(tempfile.gettempdir()) / TEMP_UPLOAD_DIRNAME

    def _ensure_base_dir(self) -> None:
        try:
            self._base_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:  # permission denied, read-only fs, ...
            logger.error("Could not create temp directory: %s", exc)
            raise FileProcessingError("Server could not stage the uploaded file.") from exc

    def _unique_path(self, suffix: str) -> Path:
        # uuid4 is unguessable and collision-safe; suffix aids local debugging only.
        safe_suffix = suffix if suffix.startswith(".") else ""
        return self._base_dir / f"{uuid.uuid4().hex}{safe_suffix}"

    @contextmanager
    def staged_file(self, data: bytes, *, suffix: str = "") -> Iterator[Path]:
        """Write ``data`` to a unique temp file, yielding its path.

        The file is deleted when the ``with`` block exits, regardless of whether
        it exited normally or via an exception. This is the guarantee that makes
        "clean up after success and after failure" structural.

        Usage::

            with temp_storage.staged_file(data, suffix=".pdf") as path:
                do_something_with(path)
            # file is gone here
        """
        self._ensure_base_dir()
        path = self._unique_path(suffix)
        try:
            try:
                path.write_bytes(data)
            except OSError as exc:  # disk full, permission denied, ...
                logger.error("Failed to write temp file: %s", exc)
                raise FileProcessingError("Server could not stage the uploaded file.") from exc

            logger.info("Temp file created (%d bytes)", len(data))
            yield path
        finally:
            self._cleanup(path)

    def _cleanup(self, path: Path) -> None:
        try:
            path.unlink(missing_ok=True)
            logger.info("Cleanup complete")
        except OSError as exc:
            # Cleanup failure must never propagate — log and move on.
            logger.warning("Temp file cleanup failed: %s", exc)
