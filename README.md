# Smooth METAR Reader

A FastAPI web app that decodes METAR aviation weather observations into a clean,
human-readable report — complete with a wind compass and a sky-cloud diagram.

Two input modes:

1. **Paste** a raw METAR string and decode it.
2. **Fetch by ICAO** — type an airport code (e.g. `KSFO`, `EGLL`) and the app
   pulls the latest observation from [aviationweather.gov] before decoding.

The METAR parser is hand-rolled — no third-party METAR libraries — so it serves
as both a working tool and a readable reference for the format.

[aviationweather.gov]: https://aviationweather.gov

## Features

- Decodes US (statute miles, inHg) and international (meters, hPa) METARs.
- Handles `AUTO` / `COR` modifiers, `CAVOK`, `VRB` and calm winds, gusts,
  variable wind ranges, fractional visibility (`1 1/2SM`, `M1/4SM`), runway
  visual range, weather phenomena with intensity and descriptor, multiple
  cloud layers (including `CB` / `TCU`), vertical visibility, and altimeter
  settings in both inHg and hPa.
- Surfaces anything it doesn't understand under `unrecognized` instead of
  silently dropping it.
- Live HTML view with a wind compass (SVG) and cloud-layer diagram.
- Typed JSON API powered by Pydantic v2.
- Fully tested — US, international, and edge-case parser suites plus API tests.

## Install & run

### With `uv` (recommended)

```bash
uv venv
uv pip install -e ".[dev]"
uv run uvicorn app.main:app --reload --port 8000
```

### With `pip`

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

Open <http://localhost:8000>.

## Run the tests

```bash
.venv/bin/pytest -v
# or: uv run pytest -v
```

## API

| Method | Path                  | Description                                |
|--------|-----------------------|--------------------------------------------|
| POST   | `/api/decode`         | Body `{"metar": "..."}` → `{ "decoded": {...} }` |
| GET    | `/api/fetch/{ICAO}`   | `{ "raw": "...", "decoded": {...} }`       |

**Error codes**

| Code | Meaning                                                  |
|------|----------------------------------------------------------|
| 400  | Malformed METAR (bad station or day/time group)          |
| 404  | No METAR available for the requested ICAO                |
| 422  | ICAO code is not four uppercase letters                  |
| 502  | Upstream timeout / HTTP error / malformed upstream METAR |

## What the parser handles

- Station identifier and day/time group
- `AUTO` / `COR` modifiers
- Wind: direction + speed, gusts, variable direction (`VRB`), calm
  (`00000KT`), variable range (`dddVddd`)
- Visibility: statute miles including fractions (`1 1/2SM`, `M1/4SM`),
  meters (`0500`, `9999`), and `CAVOK`
- Runway visual range (preserved verbatim)
- Weather phenomena with intensity, descriptor, and one or more two-letter codes
- Cloud layers (`FEW` / `SCT` / `BKN` / `OVC` + altitude + optional `CB` / `TCU`)
  and clear-sky tokens (`SKC` / `CLR` / `NSC` / `NCD`)
- Vertical visibility (`VV###`)
- Temperature / dewpoint with negative values
- Altimeter (`A####` inHg, `Q####` hPa)
- Remarks (kept verbatim after `RMK`)
- Tokens that don't match any pattern are captured in `unrecognized` rather
  than silently dropped.

## Project layout

```
app/
  main.py            FastAPI app, route handlers, error mapping
  schemas.py         Pydantic request/response models
  live_fetch.py      Async aviationweather.gov client
  config.py          Upstream URL + HTTP timeout
  parser/
    __init__.py      Public API: decode_metar, data models
    model.py         Pydantic data models for each METAR field
    tokens.py        Compiled regexes for every token type
    handlers.py      Per-token parse_* helpers
    humanize.py      ICAO/FAA code → plain-English lookups
    decoder.py       The decoding state machine
  templates/index.html
  static/css/styles.css
  static/js/{app,compass,clouds}.js
tests/
  test_parser_us.py
  test_parser_intl.py
  test_parser_edges.py
  test_api.py
```

## Acknowledgement

This project was developed with [Claude Code], Anthropic's coding agent. I'm
new to Claude Code and using small projects like this one to learn how to
collaborate with it effectively — including pair-designing the parser
state machine, drafting tests, and iterating on the frontend visualisations.
The hand-rolled METAR parser was a particularly nice fit: it has clear,
testable pieces (regexes, per-token handlers, a state machine, humanizers)
that make for tight feedback loops while learning the tool.

If you're also picking up Claude Code, feel free to use this repo as a
reference for one possible workflow: incremental commits, a small typed
data model, and tests added alongside each parser feature.

[Claude Code]: https://claude.com/claude-code
