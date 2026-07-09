"""Enumerations for the MTO domain.

All enums inherit from ``(str, Enum)`` so they:
  * serialise as human-readable strings in JSON, Swagger, and CSV (not ints);
  * validate automatically when used as Pydantic field types;
  * give us one authoritative place to extend a controlled vocabulary.

Every enum includes an ``UNKNOWN`` / catch-all member where appropriate. This is
deliberate: the AI may return a value we don't recognise, and the system's north
star is "degrade gracefully, never crash". An explicit ``UNKNOWN`` lets us accept
such a value instead of rejecting the whole extraction.
"""

from __future__ import annotations

from enum import StrEnum


class MaterialCategory(StrEnum):
    """High-level classification of an MTO line item."""

    PIPE = "Pipe"
    FITTING = "Fitting"          # elbows, tees, reducers, caps
    FLANGE = "Flange"
    VALVE = "Valve"
    GASKET = "Gasket"
    BOLT = "Bolt"                # bolt sets / stud bolts
    SUPPORT = "Support"
    INSTRUMENT = "Instrument"
    UNKNOWN = "Unknown"

    @property
    def is_continuous(self) -> bool:
        """Whether items of this category are measured by length (vs. counted).

        Only pipe is measured continuously (in metres). Everything else is a
        discrete, countable item. Centralising this here keeps the pipe-vs-
        discrete rule in one place (used by item validation).
        """
        return self is MaterialCategory.PIPE


class EndType(StrEnum):
    """Connection / end-preparation type of a component."""

    BW = "BW"          # Butt Weld
    SW = "SW"          # Socket Weld
    THD = "THD"        # Threaded
    FLGD = "FLGD"      # Flanged
    PE = "PE"          # Plain End
    UNKNOWN = "Unknown"


class Unit(StrEnum):
    """Unit of measure for an item's quantity."""

    EA = "EA"          # Each (discrete count)
    M = "M"            # Metres (continuous length)
    SET = "SET"        # Set (e.g. a bolt set, gasket set)
    NO = "NO"          # Number (dimensionless count, common on drawings)

    @property
    def is_length_unit(self) -> bool:
        """True when this unit denotes a continuous length measurement."""
        return self is Unit.M


class ProcessingStatus(StrEnum):
    """Lifecycle status of an extraction request.

    Synchronous processing today only ever returns ``COMPLETED`` or ``FAILED``.
    ``PENDING`` / ``PROCESSING`` exist now so that an asynchronous, job-based
    flow can be introduced later without changing the response contract.
    """

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ResponseMode(StrEnum):
    """Which extraction backend produced a result.

    Surfaced explicitly (rather than inferred by the client) so the frontend's
    "Mock Data" badge is a first-class part of the contract.
    """

    GEMINI = "gemini"
    MOCK = "mock"
