"""FastAPI application wiring.

Exposes two JSON endpoints and a single HTML page:

* ``GET  /``               — Jinja2 template that hosts the UI.
* ``POST /api/decode``     — decode a user-pasted METAR.
* ``GET  /api/fetch/{icao}`` — fetch the latest observation for an
  ICAO station and return both raw and decoded forms.

Errors from the parser and the upstream client are translated into
appropriate HTTP status codes (400, 404, 422, 502).
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .live_fetch import InvalidICAO, MetarNotFound, UpstreamError, fetch_metar
from .parser import DecodeError, decode_metar
from .schemas import DecodeRequest, DecodeResponse, FetchResponse

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="Smooth METAR Reader")

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    """Serve the single-page UI."""
    return templates.TemplateResponse(request, "index.html")


@app.post("/api/decode", response_model=DecodeResponse)
async def api_decode(body: DecodeRequest) -> DecodeResponse:
    """Decode a user-pasted METAR string."""
    try:
        decoded = decode_metar(body.metar)
    except DecodeError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return DecodeResponse(decoded=decoded)


@app.get("/api/fetch/{icao}", response_model=FetchResponse)
async def api_fetch(icao: str) -> FetchResponse:
    """Fetch and decode the latest METAR for an ICAO station."""
    try:
        raw = await fetch_metar(icao)
    except InvalidICAO as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    except MetarNotFound as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except UpstreamError as e:
        raise HTTPException(status_code=502, detail=str(e)) from e
    try:
        decoded = decode_metar(raw)
    except DecodeError as e:
        raise HTTPException(status_code=502, detail=f"Upstream METAR was malformed: {e}") from e
    return FetchResponse(raw=raw, decoded=decoded)
