"""Async client for fetching the latest METAR from aviationweather.gov.

The upstream API can fail in three distinct ways callers care about
(bad ICAO format, no observation available, network/HTTP failure), so
each is surfaced as its own exception type and mapped to a different
HTTP status by :mod:`app.main`.
"""

from __future__ import annotations

import re

import httpx

from .config import AVWX_URL, HTTP_TIMEOUT_SECONDS

ICAO_RE = re.compile(r"^[A-Z]{4}$")


class InvalidICAO(ValueError):
    """The supplied ICAO code isn't four uppercase letters."""


class MetarNotFound(LookupError):
    """Upstream responded successfully but returned no METAR for this station."""


class UpstreamError(RuntimeError):
    """Upstream HTTP or network failure (timeouts included)."""


async def fetch_metar(icao: str) -> str:
    """Fetch the latest raw METAR for the given ICAO code from aviationweather.gov.

    Raises :class:`InvalidICAO`, :class:`MetarNotFound`, or
    :class:`UpstreamError` depending on the failure mode. On success
    returns the first non-empty line from the upstream response.
    """
    icao_upper = icao.strip().upper()
    if not ICAO_RE.match(icao_upper):
        raise InvalidICAO(f"ICAO code must be exactly four letters; got {icao!r}")

    params = {"ids": icao_upper, "format": "raw", "taf": "false"}
    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS) as client:
            resp = await client.get(AVWX_URL, params=params)
            resp.raise_for_status()
    except httpx.TimeoutException as e:
        raise UpstreamError("Timed out contacting aviationweather.gov") from e
    except httpx.HTTPError as e:
        raise UpstreamError(f"Upstream HTTP error: {e}") from e

    text = resp.text.strip()
    if not text:
        raise MetarNotFound(f"No METAR available for {icao_upper}")
    # Response may contain multiple lines; take the first non-empty.
    first_line = next((ln for ln in text.splitlines() if ln.strip()), "")
    if not first_line:
        raise MetarNotFound(f"No METAR available for {icao_upper}")
    return first_line.strip()
