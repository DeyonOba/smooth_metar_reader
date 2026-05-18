from app.parser import decode_metar


def test_us_typical_with_gusts_and_variable_range():
    raw = "KSFO 161853Z 28012G18KT 250V310 10SM FEW015 SCT200 18/12 A3001 RMK AO2 SLP163"
    r = decode_metar(raw)
    assert r.station == "KSFO"
    assert r.observed_day == 16
    assert r.observed_time_z == "18:53"
    assert r.wind is not None
    assert r.wind.direction_deg == 280
    assert r.wind.speed_kt == 12
    assert r.wind.gust_kt == 18
    assert r.wind.variable_from_deg == 250
    assert r.wind.variable_to_deg == 310
    assert r.visibility is not None
    assert r.visibility.units == "SM"
    assert r.visibility.value == 10
    assert [c.coverage for c in r.clouds] == ["FEW", "SCT"]
    assert r.clouds[0].base_ft == 1500
    assert r.clouds[1].base_ft == 20000
    assert r.temp_dew is not None
    assert r.temp_dew.temperature_c == 18
    assert r.temp_dew.dewpoint_c == 12
    assert r.altimeter is not None
    assert r.altimeter.units == "inHg"
    assert abs(r.altimeter.value - 30.01) < 1e-9
    assert r.remarks_raw == "AO2 SLP163"
    assert r.unrecognized == []


def test_us_fractional_vis_two_token():
    raw = "KORD 161853Z 09005KT 1 1/2SM -RA BR BKN008 OVC015 05/04 A2985"
    r = decode_metar(raw)
    assert r.visibility is not None
    assert r.visibility.units == "SM"
    assert abs(r.visibility.value - 1.5) < 1e-9
    assert r.visibility.raw == "1 1/2SM"
    # Two weather tokens
    raws = [w.raw for w in r.weather]
    assert "-RA" in raws and "BR" in raws
    light_rain = next(w for w in r.weather if w.raw == "-RA")
    assert light_rain.intensity == "-"
    assert "RA" in light_rain.phenomena
    assert [c.coverage for c in r.clouds] == ["BKN", "OVC"]
    assert r.clouds[0].base_ft == 800
    assert r.clouds[1].base_ft == 1500


def test_us_very_low_vis_with_vv_and_negative_temps():
    raw = "KJFK 161853Z 36003KT M1/4SM FG VV002 M01/M02 A2992"
    r = decode_metar(raw)
    assert r.visibility is not None
    assert r.visibility.is_less_than is True
    assert abs(r.visibility.value - 0.25) < 1e-9
    assert r.vertical_visibility_ft == 200
    assert r.temp_dew is not None
    assert r.temp_dew.temperature_c == -1
    assert r.temp_dew.dewpoint_c == -2
    assert any(w.raw == "FG" for w in r.weather)


def test_calm_wind_clear():
    raw = "KPHX 161853Z 00000KT 10SM CLR 30/05 A3010"
    r = decode_metar(raw)
    assert r.wind is not None
    assert r.wind.is_calm is True
    assert r.wind.speed_kt == 0
    assert [c.coverage for c in r.clouds] == ["CLR"]


def test_variable_wind_low_speed():
    raw = "KBOS 161853Z VRB03KT 10SM SCT100 22/14 A2995"
    r = decode_metar(raw)
    assert r.wind is not None
    assert r.wind.is_variable is True
    assert r.wind.direction_deg is None
    assert r.wind.speed_kt == 3


def test_thunderstorm_cb():
    raw = "KDFW 161853Z 18025G40KT 4SM +TSRA BKN025CB OVC050 28/22 A2978 RMK FRQ LTG"
    r = decode_metar(raw)
    assert r.wind is not None
    assert r.wind.gust_kt == 40
    assert r.visibility is not None
    assert r.visibility.value == 4
    tsra = next(w for w in r.weather if w.raw == "+TSRA")
    assert tsra.intensity == "+"
    assert tsra.descriptor == "TS"
    assert tsra.phenomena == ["RA"]
    cb = next(c for c in r.clouds if c.coverage == "BKN")
    assert cb.cloud_type == "CB"
    assert cb.base_ft == 2500
    assert r.remarks_raw == "FRQ LTG"
