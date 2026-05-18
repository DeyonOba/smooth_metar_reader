"""Top-level METAR decoder.

The strategy is a small hand-written state machine rather than a full
grammar: tokens are tried against the regexes in :mod:`tokens` in the
canonical METAR order. Visibility is the only multi-token field — a
``"1 1/2SM"`` arrives as two whitespace-separated tokens and is
combined by a one-step lookahead.

Anything that doesn't match a known rule is appended to
``DecodedReport.unrecognized`` so callers can surface it instead of
silently losing data.
"""

from __future__ import annotations

from . import handlers, tokens
from .model import DecodedReport, DecodeError, Visibility


def decode_metar(raw: str) -> DecodedReport:
    """Decode a raw METAR string into a :class:`DecodedReport`.

    Raises :class:`DecodeError` if the station identifier or day/time
    group is missing or malformed. Everything past that point is
    best-effort: unparseable tokens go into ``unrecognized``.
    """
    cleaned = raw.strip()
    if not cleaned:
        raise DecodeError("Empty METAR string")

    # Drop trailing '=' which some sources append, and uppercase
    cleaned = cleaned.rstrip("=").upper()

    # Split body from remarks
    if " RMK " in f" {cleaned} ":
        body_str, _, remarks = cleaned.partition(" RMK ")
        remarks_raw: str | None = remarks.strip() or None
    elif cleaned.endswith(" RMK"):
        body_str = cleaned[: -len(" RMK")]
        remarks_raw = ""
    else:
        body_str = cleaned
        remarks_raw = None

    parts = body_str.split()
    # Drop leading METAR/SPECI keyword
    if parts and parts[0] in ("METAR", "SPECI"):
        parts.pop(0)

    if len(parts) < 2:
        raise DecodeError("METAR too short — missing station or day/time")

    station = parts[0]
    if not tokens.STATION_RE.match(station):
        raise DecodeError(f"Invalid station identifier: {station!r}")

    dt_token = parts[1]
    dt_match = tokens.DAYTIME_RE.match(dt_token)
    if not dt_match:
        raise DecodeError(f"Invalid day/time group: {dt_token!r}")
    day = int(dt_match.group(1))
    hh = dt_match.group(2)
    mm = dt_match.group(3)

    report = DecodedReport(
        raw=raw.strip(),
        station=station,
        observed_day=day,
        observed_time_z=f"{hh}:{mm}",
        remarks_raw=remarks_raw,
    )

    idx = 2
    # Optional modifier
    if idx < len(parts) and tokens.MODIFIER_RE.match(parts[idx]):
        report.modifier = parts[idx]  # type: ignore[assignment]
        idx += 1

    while idx < len(parts):
        tok = parts[idx]
        consumed = 1

        if tok in tokens.IGNORE_TOKENS:
            idx += 1
            continue

        # Wind (+ optional variable range as next token)
        if report.wind is None and tokens.WIND_RE.match(tok):
            wind = handlers.parse_wind(tok)
            if idx + 1 < len(parts) and tokens.WIND_VAR_RE.match(parts[idx + 1]):
                handlers.apply_wind_variable(wind, parts[idx + 1])
                consumed = 2
            report.wind = wind
            idx += consumed
            continue

        # CAVOK
        if tokens.CAVOK_RE.match(tok):
            report.cavok = True
            report.visibility = Visibility(raw=tok, value=10.0, units="km")
            idx += 1
            continue

        # Visibility: statute miles, possibly two-token fraction
        if report.visibility is None:
            m_whole = tokens.VIS_SM_WHOLE_RE.match(tok)
            m_frac = tokens.VIS_SM_FRACTION_RE.match(tok)
            if tokens.VIS_SM_INT_LOOKAHEAD_RE.match(tok) and idx + 1 < len(parts):
                next_tok = parts[idx + 1]
                if tokens.VIS_SM_FRACTION_RE.match(next_tok):
                    combined_raw = f"{tok} {next_tok}"
                    report.visibility = handlers.parse_visibility_sm_fraction(
                        next_tok, leading_int=int(tok), combined_raw=combined_raw
                    )
                    idx += 2
                    continue
            if m_whole:
                report.visibility = handlers.parse_visibility_sm_whole(tok)
                idx += 1
                continue
            if m_frac:
                report.visibility = handlers.parse_visibility_sm_fraction(tok)
                idx += 1
                continue
            if tokens.VIS_METERS_RE.match(tok):
                # Only treat 4-digit token as meters visibility if it's positioned plausibly
                # (i.e. before we've consumed weather/clouds). Use absence of visibility as guard.
                report.visibility = handlers.parse_visibility_meters(tok)
                idx += 1
                continue

        # RVR
        if tokens.RVR_RE.match(tok):
            report.rvr_raw.append(tok)
            idx += 1
            continue

        # Vertical visibility
        m_vv = tokens.VV_RE.match(tok)
        if m_vv:
            report.vertical_visibility_ft = int(m_vv.group(1)) * 100
            idx += 1
            continue

        # Cloud layer
        cloud = handlers.parse_cloud(tok)
        if cloud is not None:
            report.clouds.append(cloud)
            idx += 1
            continue

        # Weather phenomena
        wx = handlers.parse_weather(tok)
        if wx is not None:
            report.weather.append(wx)
            idx += 1
            continue

        # Temp/Dewpoint
        if report.temp_dew is None and tokens.TEMP_RE.match(tok):
            report.temp_dew = handlers.parse_temp_dew(tok)
            idx += 1
            continue

        # Altimeter
        if report.altimeter is None and tokens.ALTIM_RE.match(tok):
            report.altimeter = handlers.parse_altimeter(tok)
            idx += 1
            continue

        report.unrecognized.append(tok)
        idx += 1

    return report
