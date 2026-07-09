"""Gemini vision extraction provider.

The only module in the application that imports the Google GenAI SDK. It sends
the normalized drawing to Gemini in **structured-output mode** — the SDK is given
``RawExtraction`` as the ``response_schema`` and ``application/json`` as the
response MIME type, so the model returns schema-conformant JSON rather than free
text. The parsed object is validated by Pydantic before leaving this module.

Every provider failure mode — missing key, timeout, network error, empty or
malformed response — is converted into :class:`ExtractionError`. Nothing here
crashes the process; the resilient wrapper decides whether to fall back.
"""

from __future__ import annotations

import json
import logging

from google import genai
from google.genai import types
from prompts import SYSTEM_INSTRUCTION, USER_INSTRUCTION

from app.config.settings import Settings
from app.core.exceptions import ExtractionError
from app.models.enums import ResponseMode
from app.models.extraction import RawExtraction
from app.services.extractors.base import ExtractionOutcome
from app.services.upload import ProcessedImage

logger = logging.getLogger(__name__)

_IMAGE_MIME_TYPE = "image/png"


class GeminiExtractor:
    """Extracts MTO data by calling the Gemini Vision API."""

    def __init__(self, settings: Settings) -> None:
        if not settings.gemini_api_key:
            # Guard: this class must never be constructed without a key. The
            # factory guarantees this, but we fail loudly rather than silently.
            raise ExtractionError("Gemini extractor requires an API key.")
        self._settings = settings
        self._client = genai.Client(api_key=settings.gemini_api_key)

    @property
    def mode(self) -> ResponseMode:
        return ResponseMode.GEMINI

    def extract(self, image: ProcessedImage) -> ExtractionOutcome:
        logger.info("Gemini extractor: requesting extraction (model=%s)", self._settings.gemini_model)
        response_text = self._call_gemini(image.to_png_bytes())
        raw = self._parse_response(response_text)
        logger.info("Gemini extraction succeeded (%d item(s))", len(raw.items))
        return ExtractionOutcome(raw=raw, mode=ResponseMode.GEMINI)

    # -- provider call ------------------------------------------------------

    def _call_gemini(self, image_bytes: bytes) -> str:
        """Invoke the model and return its raw text (expected to be JSON)."""
        # Image first, then the instruction text, as two content parts.
        image_part = types.Part.from_bytes(data=image_bytes, mime_type=_IMAGE_MIME_TYPE)
        text_part = types.Part.from_text(text=USER_INSTRUCTION)
        try:
            response = self._client.models.generate_content(
                model=self._settings.gemini_model,
                # The SDK's own PartUnion type is invariant-incompatible with its
                # generate_content signature under strict mypy; a list of Parts is
                # a documented, valid argument, so we scope-ignore just this line.
                contents=[image_part, text_part],  # type: ignore[arg-type]
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    response_mime_type="application/json",
                    response_schema=RawExtraction,
                    http_options=types.HttpOptions(
                        timeout=int(self._settings.gemini_timeout_seconds * 1000)
                    ),
                ),
            )
        except Exception as exc:  # SDK raises a variety of provider/network errors
            logger.warning("Gemini request failed: %s", exc)
            raise ExtractionError("The AI service could not be reached or timed out.") from exc

        text = getattr(response, "text", None)
        if not text:
            logger.warning("Gemini returned an empty response")
            raise ExtractionError("The AI service returned an empty response.")
        return str(text)

    # -- parsing / validation ----------------------------------------------

    @staticmethod
    def _parse_response(text: str) -> RawExtraction:
        """Parse and validate the model's JSON into a ``RawExtraction``."""
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as exc:
            logger.warning("Gemini response was not valid JSON: %s", exc)
            raise ExtractionError("The AI service returned malformed data.") from exc

        try:
            return RawExtraction.model_validate(payload)
        except Exception as exc:  # pydantic ValidationError and friends
            logger.warning("Gemini response failed schema validation: %s", exc)
            raise ExtractionError("The AI service returned data in an unexpected shape.") from exc
