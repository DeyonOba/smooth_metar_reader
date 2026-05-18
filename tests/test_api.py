from fastapi.testclient import TestClient

from app import live_fetch
from app.main import app

client = TestClient(app)


def test_decode_endpoint_success():
    raw = "KSFO 161853Z 28012G18KT 250V310 10SM FEW015 SCT200 18/12 A3001 RMK AO2"
    resp = client.post("/api/decode", json={"metar": raw})
    assert resp.status_code == 200
    data = resp.json()
    decoded = data["decoded"]
    assert decoded["station"] == "KSFO"
    assert decoded["wind"]["direction_deg"] == 280
    assert decoded["wind"]["gust_kt"] == 18
    assert decoded["temp_dew"]["temperature_c"] == 18
    assert decoded["altimeter"]["units"] == "inHg"


def test_decode_endpoint_bad_metar():
    resp = client.post("/api/decode", json={"metar": "BAD XXXXXXX"})
    assert resp.status_code == 400


def test_fetch_endpoint_invalid_icao():
    resp = client.get("/api/fetch/ABC")
    # Pydantic input is path-level so route reaches our validator -> 422
    assert resp.status_code == 422


def test_fetch_endpoint_mocked(monkeypatch):
    async def fake_fetch(icao: str) -> str:
        assert icao == "KSFO"
        return "KSFO 161853Z 28012KT 10SM CLR 18/12 A3001"

    monkeypatch.setattr(live_fetch, "fetch_metar", fake_fetch)
    # The route imports the symbol by name, so patch it on the main module too.
    from app import main as main_mod

    monkeypatch.setattr(main_mod, "fetch_metar", fake_fetch)

    resp = client.get("/api/fetch/KSFO")
    assert resp.status_code == 200
    data = resp.json()
    assert data["raw"].startswith("KSFO")
    assert data["decoded"]["station"] == "KSFO"


def test_fetch_endpoint_not_found(monkeypatch):
    async def fake_fetch(icao: str) -> str:
        raise live_fetch.MetarNotFound("nope")

    from app import main as main_mod

    monkeypatch.setattr(main_mod, "fetch_metar", fake_fetch)
    resp = client.get("/api/fetch/ZZZZ")
    assert resp.status_code == 404


def test_index_serves_html():
    resp = client.get("/")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]
    assert "METAR" in resp.text
