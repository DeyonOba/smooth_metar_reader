"""Per-token parser functions.

Each ``parse_*`` helper takes a single METAR token (already known to
match the corresponding regex in :mod:`tokens`) and returns the
populated Pydantic model. The decoder picks tokens off the input
stream and dispatches to the relevant handler.

Functions that may legitimately reject a candidate token (e.g.
:func:`parse_weather` rejecting an unknown two-letter code) return
``None`` so the decoder can fall through to the next rule.
"""

from __future__ import annotations

import re

from . import tokens as T
from .model import Altimeter, CloudLayer, TempDew, Visibility, WeatherPhenomenon, Wind


def parse_wind(token: str) -> Wind:
    """Parse a wind token like ``24015KT`` / ``VRB03KT`` / ``00000KT``."""
    m = T.WIND_RE.match(token)
    assert m is not None
    raw_dir = m.group("dir")
    speed = int(m.group("spd"))
    gust = int(m.group("gust")) if m.group("gust") else None
    if raw_dir == "VRB":
        return Wind(raw=token, direction_deg=None, is_variable=True, speed_kt=speed, gust_kt=gust)
    direction = int(raw_dir)
    is_calm = direction == 0 and speed == 0 and gust is None
    return Wind(raw=token, direction_deg=direction, speed_kt=speed, gust_kt=gust, is_calm=is_calm)


def apply_wind_variable(wind: Wind, token: str) -> None:
    """Annotate ``wind`` with a following variable-direction range (``dddVddd``)."""
    m = T.WIND_VAR_RE.match(token)
    assert m is not None
    wind.variable_from_deg = int(m.group("from"))
    wind.variable_to_deg = int(m.group("to"))


def parse_visibility_sm_whole(token: str) -> Visibility:
    """Parse a whole-mile statute-mile visibility token (``10SM``, ``M1SM``)."""
    m = T.VIS_SM_WHOLE_RE.match(token)
    assert m is not None
    return Visibility(
        raw=token,
        value=float(m.group("n")),
        units="SM",
        is_less_than=bool(m.group("lt")),
    )


def parse_visibility_sm_fraction(token: str, leading_int: int | None = None, combined_raw: str | None = None) -> Visibility:
    """Parse a fractional SM visibility (``1/2SM`` or ``1 1/2SM`` via ``leading_int``)."""
    m = T.VIS_SM_FRACTION_RE.match(token)
    assert m is not None
    is_lt = bool(m.group("lt"))
    num = int(m.group("num"))
    den = int(m.group("den"))
    value = num / den
    if leading_int is not None:
        value += leading_int
    return Visibility(
        raw=combined_raw or token,
        value=value,
        units="SM",
        is_less_than=is_lt,
    )


def parse_visibility_meters(token: str) -> Visibility:
    """Parse a 4-digit meter visibility token; ``9999`` becomes ``10 km or more``."""
    m = T.VIS_METERS_RE.match(token)
    assert m is not None
    val = int(m.group(1))
    if val == 9999:
        # convention: 9999 means "10 km or more"
        return Visibility(raw=token, value=10.0, units="km")
    return Visibility(raw=token, value=float(val), units="M")


def parse_weather(token: str) -> WeatherPhenomenon | None:
    """Parse a weather group; returns ``None`` for tokens with unknown 2-letter codes."""
    m = T.WX_RE.match(token)
    if not m:
        return None
    intensity = m.group("intensity") or ""
    codes_str = m.group("codes")
    codes = re.findall(r"..", codes_str)
    descriptor: str | None = None
    phenomena: list[str] = []
    for c in codes:
        if c in T.DESCRIPTORS and descriptor is None:
            descriptor = c
        elif c in T.PHENOMENA:
            phenomena.append(c)
        else:
            # Token looked weather-shaped but contained an unknown code; bail
            return None
    if descriptor is None and not phenomena:
        return None
    return WeatherPhenomenon(
        raw=token,
        intensity=intensity,  # type: ignore[arg-type]
        descriptor=descriptor,
        phenomena=phenomena,
    )


def parse_cloud(token: str) -> CloudLayer | None:
    """Parse a cloud-layer or clear-sky token; ``None`` if it isn't one."""
    m = T.CLOUD_RE.match(token)
    if m:
        return CloudLayer(
            raw=token,
            coverage=m.group("cov"),  # type: ignore[arg-type]
            base_ft=int(m.group("alt")) * 100,
            cloud_type=m.group("type"),  # type: ignore[arg-type]
        )
    m = T.CLEAR_RE.match(token)
    if m:
        return CloudLayer(raw=token, coverage=m.group("cov"))  # type: ignore[arg-type]
    return None


def parse_temp_dew(token: str) -> TempDew:
    """Parse a ``TT/DD`` temperature/dewpoint token (``M`` prefix = negative)."""
    m = T.TEMP_RE.match(token)
    assert m is not None

    def _n(s: str) -> int:
        if s.startswith("M"):
            return -int(s[1:])
        return int(s)

    return TempDew(raw=token, temperature_c=_n(m.group("t")), dewpoint_c=_n(m.group("d")))


def parse_altimeter(token: str) -> Altimeter:
    """Parse an altimeter token — ``A####`` (inHg/100) or ``Q####`` (hPa)."""
    m = T.ALTIM_RE.match(token)
    assert m is not None
    units = m.group("u")
    raw_val = int(m.group("v"))
    if units == "A":
        return Altimeter(raw=token, value=raw_val / 100.0, units="inHg")
    return Altimeter(raw=token, value=float(raw_val), units="hPa")
