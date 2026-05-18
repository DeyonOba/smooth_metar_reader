import pytest

from app.parser import DecodeError, decode_metar


def test_unrecognized_token_tolerated():
    raw = "KSFO 161853Z 28012KT 10SM CLR 18/12 A3001 WS020/27050KT"
    r = decode_metar(raw)
    assert r.station == "KSFO"
    assert "WS020/27050KT" in r.unrecognized


def test_malformed_station_raises():
    with pytest.raises(DecodeError):
        decode_metar("BAD 161853Z 28012KT 10SM CLR 18/12 A3001")


def test_malformed_daytime_raises():
    with pytest.raises(DecodeError):
        decode_metar("KSFO XXXXXXX 28012KT 10SM CLR 18/12 A3001")


def test_empty_raises():
    with pytest.raises(DecodeError):
        decode_metar("")


def test_strips_leading_metar_and_trailing_equals():
    raw = "METAR KSFO 161853Z 28012KT 10SM CLR 18/12 A3001="
    r = decode_metar(raw)
    assert r.station == "KSFO"
    assert r.altimeter is not None


def test_speci_prefix():
    raw = "SPECI KSFO 161853Z 28012KT 10SM CLR 18/12 A3001"
    r = decode_metar(raw)
    assert r.station == "KSFO"


def test_humanize_descriptions():
    raw = "KDFW 161853Z 18025G40KT 4SM +TSRA BKN025CB OVC050 28/22 A2978"
    r = decode_metar(raw)
    assert r.wind is not None
    desc = r.wind.description
    assert "180" in desc and "25" in desc and "40" in desc
    tsra = next(w for w in r.weather if w.raw == "+TSRA")
    text = tsra.description
    assert "heavy" in text and "thunderstorm" in text and "rain" in text
    cb = next(c for c in r.clouds if c.cloud_type == "CB")
    assert "cumulonimbus" in cb.description
    assert "2,500" in cb.description
