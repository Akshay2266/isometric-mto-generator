"""Mock extraction provider.

Used when no API key is configured (or mock mode is forced). It returns a
realistic, professionally-formatted sample MTO that closely resembles what
Gemini would produce, so the entire pipeline and frontend behave identically —
the only observable difference is ``mode == "mock"``.

The sample is deliberately hand-crafted to exercise multiple categories (pipe,
fittings, flange, valve) and to include the kind of flanged joint that the
normalization layer will expand into gaskets and bolt sets.
"""

from __future__ import annotations

import logging

from app.models.enums import ResponseMode
from app.models.extraction import RawExtraction, RawItem, RawMetadata
from app.services.extractors.base import ExtractionOutcome
from app.services.upload import ProcessedImage

logger = logging.getLogger(__name__)


class MockExtractor:
    """A deterministic, offline extractor returning sample MTO data."""

    @property
    def mode(self) -> ResponseMode:
        return ResponseMode.MOCK

    def extract(self, image: ProcessedImage) -> ExtractionOutcome:
        logger.info("Mock extractor: returning sample MTO (no AI call made)")
        raw = RawExtraction(
            metadata=RawMetadata(
                drawing_number="ISO-1001-A",
                line_number='6"-P-1503-A1A',
                revision="R2",
                sheet="1 of 1",
                project="Sample Refinery Unit 15",
                service="Crude Oil",
            ),
            items=[
                RawItem(
                    category="Pipe",
                    description='Pipe, Seamless, ASTM A106 Gr.B',
                    pipe_size='6"',
                    schedule="SCH 40",
                    material="ASTM A106 Gr.B",
                    end_type="BW",
                    quantity=12.5,
                    unit="M",
                    length_m=12.5,
                    confidence=0.94,
                ),
                RawItem(
                    category="Fitting",
                    description='90° Long Radius Elbow, ASTM A234 WPB',
                    pipe_size='6"',
                    schedule="SCH 40",
                    material="ASTM A234 WPB",
                    end_type="BW",
                    quantity=3,
                    unit="EA",
                    confidence=0.9,
                ),
                RawItem(
                    category="Fitting",
                    description='Reducing Tee 6"x4", ASTM A234 WPB',
                    pipe_size='6"',
                    schedule="SCH 40",
                    material="ASTM A234 WPB",
                    end_type="BW",
                    quantity=1,
                    unit="EA",
                    confidence=0.82,
                ),
                RawItem(
                    category="Flange",
                    description='Weld Neck Flange 6", Class 150, ASTM A105',
                    pipe_size='6"',
                    schedule="SCH 40",
                    material="ASTM A105",
                    end_type="FLGD",
                    quantity=2,
                    unit="EA",
                    confidence=0.88,
                ),
                RawItem(
                    category="Valve",
                    description='Gate Valve 6", Class 150, Flanged',
                    pipe_size='6"',
                    material="ASTM A216 WCB",
                    end_type="FLGD",
                    quantity=1,
                    unit="EA",
                    confidence=0.86,
                ),
            ],
        )
        return ExtractionOutcome(raw=raw, mode=ResponseMode.MOCK)
