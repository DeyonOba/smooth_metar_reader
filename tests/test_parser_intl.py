from app.parser import decode_metar


def test_international_auto_meters_hpa():
    raw = "EGLL 161850Z AUTO 24015KT 9999 FEW035 SCT250 15/09 Q1013 NOSIG"
    r = decode_metar(raw)
    assert r.station == "EGLL"
    assert r.modifier == "AUTO"
    assert r.wind is not None
    assert r.wind.direction_deg == 240
    assert r.visibility is not None
    assert r.visibility.units == "km"
    assert r.visibility.value == 10
    assert r.altimeter is not None
    assert r.altimeter.units == "hPa"
    assert r.altimeter.value == 1013
    assert r.unrecognized == []  # NOSIG should be ignored, not unrecognized


def test_low_intl_vis_with_rvr():
    raw = "LFPG 161830Z 12008KT 0500 R26R/0600FT FG OVC002 03/03 Q1008"
    r = decode_metar(raw)
    assert r.visibility is not None
    assert r.visibility.units == "M"
    assert r.visibility.value == 500
    assert r.rvr_raw == ["R26R/0600FT"]
    assert any(w.raw == "FG" for w in r.weather)
    assert r.clouds[0].coverage == "OVC"
    assert r.clouds[0].base_ft == 200


def test_cavok():
    raw = "LIRF 161850Z 27010KT CAVOK 22/10 Q1015"
    r = decode_metar(raw)
    assert r.cavok is True
    assert r.visibility is not None
    assert r.visibility.units == "km"
    assert r.clouds == []
