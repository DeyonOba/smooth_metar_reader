"""Compiled regular expressions for individual METAR tokens.

Each pattern matches one well-formed token type — station identifier,
day/time group, wind, visibility, weather phenomena, clouds, etc.

Keeping the regexes here (separate from :mod:`handlers` and
:mod:`decoder`) makes it easy to scan the full set of grammar rules
in one place when extending the parser.
"""

import re

STATION_RE = re.compile(r"^[A-Z]{4}$")
DAYTIME_RE = re.compile(r"^(\d{2})(\d{2})(\d{2})Z$")
MODIFIER_RE = re.compile(r"^(AUTO|COR)$")

WIND_RE = re.compile(r"^(?P<dir>\d{3}|VRB)(?P<spd>\d{2,3})(G(?P<gust>\d{2,3}))?KT$")
WIND_VAR_RE = re.compile(r"^(?P<from>\d{3})V(?P<to>\d{3})$")

# Statute mile visibility tokens
VIS_SM_WHOLE_RE = re.compile(r"^(?P<lt>M)?(?P<n>\d{1,2})SM$")
VIS_SM_FRACTION_RE = re.compile(r"^(?P<lt>M)?(?P<num>\d+)/(?P<den>\d+)SM$")
# Bare integer that may pair with the following fraction token (e.g. "1 1/2SM").
VIS_SM_INT_LOOKAHEAD_RE = re.compile(r"^\d+$")

# Meters visibility (international): four digits or 9999.
VIS_METERS_RE = re.compile(r"^(\d{4})$")
CAVOK_RE = re.compile(r"^CAVOK$")

# Runway visual range, e.g. R26R/0600FT, R09/M0150V0300FT, R26/2000
RVR_RE = re.compile(r"^R\d{2}[LCR]?/[MP]?\d{4}(V[MP]?\d{4})?(FT)?$")

# Weather phenomena. Intensity (+|-|VC) optional; descriptor optional; one or more 2-letter codes.
DESCRIPTORS = {"MI", "PR", "BC", "DR", "BL", "SH", "TS", "FZ"}
PHENOMENA = {
    # precipitation
    "DZ", "RA", "SN", "SG", "IC", "PL", "GR", "GS", "UP",
    # obscuration
    "BR", "FG", "FU", "VA", "DU", "SA", "HZ", "PY",
    # other
    "PO", "SQ", "FC", "SS", "DS",
}
_WX_CODE = r"(?:MI|PR|BC|DR|BL|SH|TS|FZ|DZ|RA|SN|SG|IC|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PY|PO|SQ|FC|SS|DS)"
WX_RE = re.compile(rf"^(?P<intensity>[+-]|VC)?(?P<codes>(?:{_WX_CODE})+)$")

# Cloud layer
CLOUD_RE = re.compile(
    r"^(?P<cov>FEW|SCT|BKN|OVC)(?P<alt>\d{3})(?P<type>CB|TCU)?$"
)
CLEAR_RE = re.compile(r"^(?P<cov>SKC|CLR|NSC|NCD)$")
VV_RE = re.compile(r"^VV(\d{3})$")

# Temperature/dewpoint: TT/DD with optional M prefix
TEMP_RE = re.compile(r"^(?P<t>M?\d{2})/(?P<d>M?\d{2})$")

# Altimeter: A#### inHg, Q#### hPa
ALTIM_RE = re.compile(r"^(?P<u>[AQ])(?P<v>\d{4})$")

# Trend/Other ignorable tokens that should not appear as unrecognized
IGNORE_TOKENS = {"NOSIG", "TEMPO", "BECMG", "NSW"}
