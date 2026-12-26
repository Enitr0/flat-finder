"""
Shared helpers every site module uses:
  - one HTTP session with browser-like headers + polite delays
  - debug dumps (so when a site changes, you can see what it sent)
  - small parsers for layout ("2+kk"), area ("45 m²") and prices
  - the Listing format every site gets normalized into
"""

import json
import os
import re
import time
from dataclasses import dataclass, asdict, field

import requests

import config

DEBUG = False  # main.py switches this on with --debug

_session = requests.Session()
_session.headers.update({
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"),
    "Accept-Language": "cs-CZ,cs;q=0.9,en;q=0.8",
})
_last_request = 0.0


def _wait():
    global _last_request
    gap = time.time() - _last_request
    if gap < config.REQUEST_DELAY:
        time.sleep(config.REQUEST_DELAY - gap)
    _last_request = time.time()


def get(url, **kw):
    _wait()
    return _session.get(url, timeout=20, **kw)


def post(url, **kw):
    _wait()
    return _session.post(url, timeout=20, **kw)


def dump_debug(name, content):
    """Save a raw response to output/debug/ so it can be inspected."""
    if not DEBUG:
        return
    path = os.path.join(config.OUTPUT_DIR, "debug")
    os.makedirs(path, exist_ok=True)
    fname = os.path.join(path, name)
    mode = "w"
    if not isinstance(content, str):
        content = json.dumps(content, ensure_ascii=False, indent=2)
    with open(fname, mode, encoding="utf-8") as f:
        f.write(content)
    print(f"    [debug] saved {fname}")


# ---------------------------------------------------------------- parsing

def extract_next_data(html):
    """Next.js sites embed their page data as JSON in a <script id="__NEXT_DATA__">."""
    m = re.search(r'<script[^>]+id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError:
        return None


def walk(obj):
    """Yield every dict nested anywhere inside a JSON structure."""
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from walk(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk(v)


_LAYOUT_RE = re.compile(r"(\d)\s*\+\s*(kk|\d)", re.I)


def parse_layout(text):
    """'Pronájem bytu 2+kk 45 m²' -> '2+kk'. Also handles garsoniéra and pokoj."""
    if not text:
        return None
    t = text.lower()
    if "garson" in t:
        return "garsoniera"
    m = _LAYOUT_RE.search(t)
    if m:
        return f"{m.group(1)}+{m.group(2).lower()}"
    # Only a ROOM listing, not "obývací pokoj" (living room) in a flat ad
    if re.search(r"(pronájem|pronajmu|nabízím|volný)\s+pokoj|^\s*pokoj\b", t):
        return "pokoj"
    return None


_AREA_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*m(?:²|2)", re.I)


def parse_area(text):
    if not text:
        return None
    m = _AREA_RE.search(text.replace("\xa0", " "))
    return float(m.group(1).replace(",", ".")) if m else None


def to_int(value):
    """Turn 15000, '15 000 Kč', '15000.0' into 15000. None if it isn't a price."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(value)
    if isinstance(value, dict):  # e.g. {"value_raw": 15000, "unit": "za měsíc"}
        for k in ("value_raw", "value", "amount"):
            if k in value:
                return to_int(value[k])
        return None
    digits = re.sub(r"[^\d]", "", str(value))
    return int(digits) if digits else None


# ---------------------------------------------------------------- the common format

@dataclass
class Listing:
    source: str
    id: str
    title: str
    url: str
    price_czk: int | None = None      # rent
    charges_czk: int | None = None    # fees/utilities, if the site lists them
    layout: str | None = None         # "1+kk", "2+1", "garsoniera", "pokoj"...
    area_m2: float | None = None
    address: str = ""
    lat: float | None = None
    lon: float | None = None
    flatshare: bool | None = None     # True if the site itself flags it as shared
    description: str = ""             # snippet of ad text, used by filters only
    is_new: bool = field(default=False)

    @property
    def total_czk(self):
        if self.price_czk is None:
            return None
        return self.price_czk + (self.charges_czk or 0)

    @property
    def price_per_m2(self):
        if self.total_czk and self.area_m2:
            return round(self.total_czk / self.area_m2)
        return None

    def to_row(self):
        row = asdict(self)
        row.pop("description")
        row["total_czk"] = self.total_czk
        row["price_per_m2"] = self.price_per_m2
        return row
