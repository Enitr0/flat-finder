"""
The daily cloud scan (run by GitHub Actions, see .github/workflows/scrape.yml).

Unlike main.py it does NOT apply your price/size/district filters: the phone
app does that, so you can change them in the app. It only:

  1. scrapes every site
  2. tags each listing: districts, flatshare?, junk?
  3. merges with the previous scan, so every listing keeps its "first seen" time
  4. writes docs/data/listings.json for the app

Run locally:  python cloud.py --out ../docs/data/listings.json
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone

import common
import config
from districts import districts_of, district_from_gps
from sites import sreality, bezrealitky, idnes, bazos

SITES = {"sreality": sreality, "bezrealitky": bezrealitky, "idnes": idnes, "bazos": bazos}

# How deep to read each site. Sreality/Bezrealitky return big pages,
# iDNES/Bazoš 20 per page (newest first), so they're capped.
PAGES = {"sreality": 20, "bezrealitky": 40, "idnes": 40, "bazos": 50}

# Throw away things no one on a student budget wants, to keep the file small.
MIN_PRICE, MAX_PRICE = 3000, 40000


def flags(l):
    f = config.FILTERS
    text = f"{l.title} {l.description} {l.address}".lower()
    title = l.title.lower()
    flatshare = bool(l.flatshare) or l.layout == "pokoj" or \
        any(k in text for k in f["flatshare_keywords"])
    junk = any(k in text for k in f["junk_keywords"]) or \
        any(k in title for k in f["junk_title_keywords"])
    return flatshare, junk


def to_record(l, now):
    flatshare, junk = flags(l)
    d = districts_of(l.address) or district_from_gps(l.lat, l.lon)
    return {
        "k": f"{l.source}:{l.id}",
        "src": l.source,
        "t": l.title,
        "u": l.url,
        "p": l.price_czk,
        "c": l.charges_czk,
        "lay": l.layout,
        "a": l.area_m2,
        "adr": l.address,
        "d": sorted(d),
        "fs": flatshare,
        "j": junk,
        "first": now,
        "last": now,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="../docs/data/listings.json")
    args = ap.parse_args()
    common.DEBUG = "--debug" in sys.argv

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")

    old = {}
    if os.path.exists(args.out):
        with open(args.out, encoding="utf-8") as f:
            old = {r["k"]: r for r in json.load(f).get("listings", [])}

    records, site_stats = {}, {}
    for name, mod in SITES.items():
        print(f"\n== {name} ==", flush=True)
        try:
            got = mod.scrape(PAGES[name])
            ok = len(got) > 0
        except Exception as e:
            print(f"  !! failed: {e!r}")
            got, ok = [], False

        kept = 0
        for l in got:
            if l.price_czk is None or not (MIN_PRICE <= l.price_czk <= MAX_PRICE):
                continue
            r = to_record(l, now)
            if r["k"] in old:
                r["first"] = old[r["k"]]["first"]   # keep when we first saw it
            records[r["k"]] = r
            kept += 1

        if not ok:
            # Site broke today: keep yesterday's listings from it instead of
            # wiping them, so a temporary block doesn't empty the app.
            carried = [r for r in old.values() if r["src"] == name]
            for r in carried:
                records.setdefault(r["k"], r)
            print(f"  site failed -> kept {len(carried)} listings from the previous scan")
        site_stats[name] = {"ok": ok, "count": kept}
        print(f"  -> {kept} listings kept", flush=True)

    new_count = sum(1 for k in records if k not in old)
    out = {
        "scanned_at": now,
        "sites": site_stats,
        "new_this_scan": new_count,
        "listings": sorted(records.values(), key=lambda r: r["first"], reverse=True),
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))

    print(f"\nTotal {len(records)} listings, {new_count} new since last scan -> {args.out}")
    if not any(s["ok"] for s in site_stats.values()):
        sys.exit(1)   # every site failed: make the GitHub run show red


if __name__ == "__main__":
    main()
