"""
Sreality.cz — Prague flats for rent.

Sreality rebuilt its site in 2025-26 and killed the old /api/cs/v2/estates
endpoint (404). The site now uses:

    GET https://www.sreality.cz/api/v1/estates/search
        ?category_main_cb=1        (1 = flats)
        &category_type_cb=2        (2 = rent)
        &locality_country_id=112
        &locality_district_id=47   (47 = Prague)
        &limit=500&offset=0

    -> {"pagination": {"limit", "offset", "total"}, "results": [ {...}, ... ]}

Each result has: hash_id, advert_name ("Pronájem bytu 1+kk 28 m²"), price_czk,
category_sub_cb {"name","value"}, locality {city_seo_name, citypart_seo_name,
street_seo_name, gps_lat, gps_lon, ...}.

Field names come from github.com/ZMAN-91/prague-reality-scraper (verified
against the live API there).
"""

from common import Listing, get, dump_debug, parse_layout, parse_area, to_int

API = "https://www.sreality.cz/api/v1/estates/search"
PER_PAGE = 500
PRAGUE = 47

SUB_CB = {2: "1+kk", 3: "1+1", 4: "2+kk", 5: "2+1", 6: "3+kk", 7: "3+1",
          8: "4+kk", 9: "4+1", 10: "5+kk", 11: "5+1", 12: "6-a-vice",
          16: "atypicky", 47: "pokoj"}


def scrape(max_pages):
    out = []
    offset = 0
    for page in range(1, max_pages + 1):
        params = {
            "category_main_cb": 1,
            "category_type_cb": 2,
            "locality_country_id": 112,
            "locality_district_id": PRAGUE,
            "limit": PER_PAGE,
            "offset": offset,
        }
        r = get(API, params=params, headers={"Accept": "application/json"})
        if r.status_code != 200:
            print(f"  sreality page {page}: HTTP {r.status_code}, stopping")
            dump_debug(f"sreality_error_page{page}.txt", r.text[:5000])
            break
        data = r.json()
        if page == 1:
            dump_debug("sreality_api_page1.json", data)

        results = data.get("results") or []
        total = (data.get("pagination") or {}).get("total")
        print(f"  sreality page {page}: {len(results)} listings (site total: {total})")
        for raw in results:
            try:
                out.append(_parse(raw))
            except Exception as e:   # one weird listing shouldn't kill the run
                print(f"    skipped one listing: {e!r}")

        offset += len(results)
        if not results or (isinstance(total, int) and offset >= total):
            break
    return out


def _value(enum):
    """Sreality enums look like {"name": "2+kk", "value": 4}; 0 = unspecified."""
    if isinstance(enum, dict):
        v = enum.get("value")
        if isinstance(v, int) and v:
            return v
    return None


def _seo(s):
    return s.strip() if isinstance(s, str) and s.strip() else None


def _parse(raw):
    name = raw.get("advert_name") or raw.get("name") or ""
    hash_id = raw.get("hash_id") or raw.get("id")
    loc = raw.get("locality") if isinstance(raw.get("locality"), dict) else {}

    layout = SUB_CB.get(_value(raw.get("category_sub_cb"))) or parse_layout(name)

    city = _seo(loc.get("city_seo_name")) or "praha"
    part = _seo(loc.get("citypart_seo_name"))
    street = _seo(loc.get("street_seo_name"))

    # Human-readable address. Also add any plain-text locality names the API
    # sends (district, quarter...) so the district filter has more to go on.
    bits = [p.replace("-", " ").title() for p in (street, part, city) if p]
    for k, v in loc.items():
        if isinstance(v, str) and k.endswith("name") and not k.endswith("seo_name"):
            bits.append(v)
    address = ", ".join(dict.fromkeys(bits))   # dedupe, keep order

    url = (f"https://www.sreality.cz/detail/pronajem/byt/{layout or 'atypicky'}/"
           f"{city}-{part or city}-{street or ''}/{hash_id}")

    price = None
    for k in ("price_summary_czk", "price_czk", "price"):
        price = to_int(raw.get(k))
        if price:
            break

    area = parse_area(name)
    if area is None and price and to_int(raw.get("price_czk_m2")):
        area = round(price / to_int(raw["price_czk_m2"]), 1)

    return Listing(
        source="sreality",
        id=str(hash_id),
        title=name,
        url=url,
        price_czk=price if price and price > 1 else None,   # 0/1 Kč = "price on request"
        layout=layout,
        area_m2=area,
        address=address,
        lat=loc.get("gps_lat"), lon=loc.get("gps_lon"),
        flatshare=True if layout == "pokoj" else None,
        description=raw.get("advert_description") or "",
    )
