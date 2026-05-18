"""HTTP request/response models for the public JSON API."""

from pydantic import BaseModel, Field

from app.parser.model import DecodedReport


class DecodeRequest(BaseModel):
    """Body for ``POST /api/decode`` — a single raw METAR string."""

    metar: str = Field(..., min_length=1, max_length=2000)


class DecodeResponse(BaseModel):
    """Response for ``POST /api/decode``."""

    decoded: DecodedReport


class FetchResponse(BaseModel):
    """Response for ``GET /api/fetch/{ICAO}`` — both raw and decoded forms."""

    raw: str
    decoded: DecodedReport
