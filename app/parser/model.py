"""Pydantic data models for a decoded METAR report.

Each model corresponds to one logical field in a METAR observation
(wind, visibility, clouds, temperature, etc.). The top-level container
is :class:`DecodedReport`, which the parser populates field by field.

Every component model owns a ``raw`` attribute so callers can always
recover the exact token(s) that produced the structured value — useful
for debugging or for highlighting tokens in the UI.

Human-readable strings are exposed via ``description`` properties so
the API can serialize them alongside the structured fields.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class Wind(BaseModel):
    """Decoded wind group (e.g. ``24015G25KT`` or ``VRB03KT``)."""

    raw: str
    direction_deg: int | None = None
    is_variable: bool = False
    is_calm: bool = False
    speed_kt: int = 0
    gust_kt: int | None = None
    variable_from_deg: int | None = None
    variable_to_deg: int | None = None

    @property
    def description(self) -> str:
        if self.is_calm:
            return "Calm"
        parts: list[str] = []
        if self.is_variable and self.direction_deg is None:
            parts.append("Variable direction")
        else:
            parts.append(f"From {self.direction_deg:03d}°")
        parts.append(f"at {self.speed_kt} kt")
        if self.gust_kt is not None:
            parts.append(f"gusting {self.gust_kt} kt")
        if self.variable_from_deg is not None and self.variable_to_deg is not None:
            parts.append(
                f"variable {self.variable_from_deg:03d}°–{self.variable_to_deg:03d}°"
            )
        return ", ".join(parts)


class Visibility(BaseModel):
    """Prevailing visibility in statute miles, meters, or kilometers."""

    raw: str
    value: float
    units: Literal["SM", "M", "km"]
    is_less_than: bool = False

    @property
    def description(self) -> str:
        prefix = "Less than " if self.is_less_than else ""
        if self.units == "SM":
            return f"{prefix}{_fmt_float(self.value)} statute miles"
        if self.units == "km":
            return f"{prefix}{_fmt_float(self.value)} km or more"
        return f"{prefix}{int(self.value)} meters"


class WeatherPhenomenon(BaseModel):
    """One weather group, e.g. ``+TSRA`` = heavy thunderstorm with rain."""

    raw: str
    intensity: Literal["-", "+", "VC", ""] = ""
    descriptor: str | None = None
    phenomena: list[str] = Field(default_factory=list)

    @property
    def description(self) -> str:
        from .humanize import describe_weather  # local import to avoid cycle

        return describe_weather(self)


class CloudLayer(BaseModel):
    """A single cloud layer or clear-sky token (``FEW030``, ``SKC``, ...)."""

    raw: str
    coverage: Literal["FEW", "SCT", "BKN", "OVC", "SKC", "CLR", "NSC", "NCD"]
    base_ft: int | None = None
    cloud_type: Literal["CB", "TCU"] | None = None

    @property
    def description(self) -> str:
        from .humanize import describe_cloud  # local import to avoid cycle

        return describe_cloud(self)


class TempDew(BaseModel):
    """Temperature / dewpoint pair in degrees Celsius."""

    raw: str
    temperature_c: int
    dewpoint_c: int


class Altimeter(BaseModel):
    """Altimeter setting — inches of mercury (``A####``) or hectopascals (``Q####``)."""

    raw: str
    value: float
    units: Literal["inHg", "hPa"]

    @property
    def description(self) -> str:
        if self.units == "inHg":
            return f"{self.value:.2f} inHg"
        return f"{int(self.value)} hPa"


class DecodedReport(BaseModel):
    """Top-level decoded METAR.

    Optional fields are ``None`` when the corresponding group was absent
    from the raw report. Tokens the parser could not classify land in
    ``unrecognized`` so nothing is silently dropped.
    """

    raw: str
    station: str
    observed_day: int
    observed_time_z: str  # "HH:MM"
    modifier: Literal["AUTO", "COR"] | None = None
    wind: Wind | None = None
    visibility: Visibility | None = None
    cavok: bool = False
    weather: list[WeatherPhenomenon] = Field(default_factory=list)
    clouds: list[CloudLayer] = Field(default_factory=list)
    vertical_visibility_ft: int | None = None
    temp_dew: TempDew | None = None
    altimeter: Altimeter | None = None
    rvr_raw: list[str] = Field(default_factory=list)
    remarks_raw: str | None = None
    unrecognized: list[str] = Field(default_factory=list)


class DecodeError(ValueError):
    """Raised when a METAR cannot be parsed (bad station or day/time)."""


def _fmt_float(v: float) -> str:
    if v == int(v):
        return str(int(v))
    if abs(v - round(v, 2)) < 1e-9:
        s = f"{v:.2f}".rstrip("0").rstrip(".")
        return s
    return f"{v:.3f}"
