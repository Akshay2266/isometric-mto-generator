"""Shared pytest fixtures: in-memory sample files.

We generate valid PNG/JPG/PDF bytes at runtime (rather than committing binary
fixtures) so the test data is transparent and version-control-friendly.
"""

from __future__ import annotations

from io import BytesIO

import fitz  # PyMuPDF
import pytest
from PIL import Image


def _solid_image_bytes(fmt: str, size: tuple[int, int] = (400, 300)) -> bytes:
    buffer = BytesIO()
    Image.new("RGB", size, color=(200, 210, 220)).save(buffer, format=fmt)
    return buffer.getvalue()


@pytest.fixture
def png_bytes() -> bytes:
    return _solid_image_bytes("PNG")


@pytest.fixture
def jpg_bytes() -> bytes:
    return _solid_image_bytes("JPEG")


@pytest.fixture
def pdf_bytes() -> bytes:
    """A single-page PDF containing a little text."""
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), "ISO-1001 Sample Drawing")
    data: bytes = document.tobytes()
    document.close()
    return data


@pytest.fixture
def large_png_bytes() -> bytes:
    """A wide PNG that exceeds the default normalisation dimension limit."""
    return _solid_image_bytes("PNG", size=(5000, 1000))


@pytest.fixture
def corrupt_pdf_bytes() -> bytes:
    """Valid PDF signature but a broken body — passes validation, fails render."""
    return b"%PDF-1.4\nthis is not a real pdf body"


@pytest.fixture
def corrupt_image_bytes() -> bytes:
    """Valid PNG signature but truncated/garbage body."""
    return b"\x89PNG\r\n\x1a\n" + b"\x00\x01\x02broken"
