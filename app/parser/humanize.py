"""Translate weather and cloud groups into plain-English phrases.

The lookup tables (``INTENSITY``, ``DESCRIPTOR``, ``PHENOMENON``,
``CLOUD_COVERAGE``) follow the abbreviations defined in the ICAO and
FAA METAR conventions. They are used by the ``description`` properties
on :class:`~app.parser.model.WeatherPhenomenon` and
:class:`~app.parser.model.CloudLayer`.
"""

from __future__ import annotations

from .model import CloudLayer, WeatherPhenomenon

INTENSITY = {"-": "light", "+": "heavy", "VC": "in the vicinity", "": ""}

DESCRIPTOR = {
    "MI": "shallow",
    "PR": "partial",
    "BC": "patches of",
    "DR": "low drifting",
    "BL": "blowing",
    "SH": "showers of",
    "TS": "thunderstorm with",
    "FZ": "freezing",
}

PHENOMENON = {
    "DZ": "drizzle",
    "RA": "rain",
    "SN": "snow",
    "SG": "snow grains",
    "IC": "ice crystals",
    "PL": "ice pellets",
    "GR": "hail",
    "GS": "small hail",
    "UP": "unknown precipitation",
    "BR": "mist",
    "FG": "fog",
    "FU": "smoke",
    "VA": "volcanic ash",
    "DU": "widespread dust",
    "SA": "sand",
    "HZ": "haze",
    "PY": "spray",
    "PO": "dust whirls",
    "SQ": "squalls",
    "FC": "funnel cloud",
    "SS": "sandstorm",
    "DS": "duststorm",
}

CLOUD_COVERAGE = {
    "FEW": "Few clouds",
    "SCT": "Scattered clouds",
    "BKN": "Broken clouds",
    "OVC": "Overcast",
    "SKC": "Sky clear",
    "CLR": "Clear below 12,000 ft",
    "NSC": "No significant cloud",
    "NCD": "No cloud detected",
}


def describe_weather(w: WeatherPhenomenon) -> str:
    parts: list[str] = []
    intensity = INTENSITY.get(w.intensity, "")
    if intensity:
        parts.append(intensity)
    if w.descriptor:
        parts.append(DESCRIPTOR.get(w.descriptor, w.descriptor.lower()))
    phen = [PHENOMENON.get(p, p.lower()) for p in w.phenomena]
    if phen:
        parts.append(" and ".join(phen))
    text = " ".join(parts).strip()
    return text or w.raw


def describe_cloud(c: CloudLayer) -> str:
    base = CLOUD_COVERAGE.get(c.coverage, c.coverage)
    if c.base_ft is not None:
        suffix = f" at {c.base_ft:,} ft"
    else:
        suffix = ""
    type_suffix = ""
    if c.cloud_type == "CB":
        type_suffix = " (cumulonimbus)"
    elif c.cloud_type == "TCU":
        type_suffix = " (towering cumulus)"
    return f"{base}{suffix}{type_suffix}"
