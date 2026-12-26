"""
Bezrealitky.cz — Prague flats for rent (no agency fees!).

Plan A: their GraphQL API (the same one their website calls).
Plan B: the search results page's embedded Next.js data.
"""

from common import Listing, get, post, dump_debug, extract_next_data, walk, \
    parse_layout, to_int

GRAPHQL = "https://api.bezrealitky.cz/graphql/"
SEARCH_PAGE = "https://www.bezrealitky.cz/vypis/nabidka-pronajem/byt/praha"
DETAIL = "https://www.bezrealitky.cz/nemovitosti-byty-domy/"
PRAGUE_OSM_ID = "R435514"   # OpenStreetMap relation id for Prague
PER_PAGE = 50

DISPOSITIONS = {
    "GARSONIERA": "garsoniera", "DISP_1_KK": "1+kk", "DISP_1_1": "1+1",
    "DISP_2_KK": "2+kk", "DISP_2_1": "2+1", "DISP_3_KK": "3+kk", "DISP_3_1": "3+1",
    "DISP_4_KK": "4+kk", "DISP_4_1": "4+1", "DISP_5_KK": "5+kk", "DISP_5_1": "5+1",
    "DISP_6_KK": "6+kk", "DISP_6_1": "6+1", "DISP_7_KK": "7+kk", "DISP_7_1": "7+1",
    "OSTATNI": "jine", "UNDEFINED": None,
}

# Fields we ask for. If the API rejects one (sites rename things), we retry
# with the smaller set.
FIELDS_FULL = "id uri disposition surface price charges currency roommate address(locale: CS) gps { lat lng }"
FIELDS_MIN = "id uri disposition surface price charges address(locale: CS) gps { lat lng }"

QUERY = """
query ListAdverts($offset: Int, $limit: Int) {
  listAdverts(
    offerType: [PRONAJEM]
    estateType: [BYT]
    regionOsmIds: ["%s"]
    order: TIMEORDER_DESC
    limit: $limit
    offset: $offset
  ) {
    totalCount
    list { %s }
  }
}
"""


def scrape(max_pages):
    try:
        listings = list(_scrape_graphql(max_pages))
        if listings:
            return listings
        print("  Bezrealitky API returned nothing, trying the search page instead...")
    except Exception as e:
        print(f"  Bezrealitky API failed ({e}); trying the search page instead...")
    return list(_scrape_html(max_pages))


# ---------------------------------------------------------------- Plan A: GraphQL

def _query(fields, offset):
    body = {
        "operationName": "ListAdverts",
        "query": QUERY % (PRAGUE_OSM_ID, fields),
        "variables": {"offset": offset, "limit": PER_PAGE},
    }
    r = post(GRAPHQL, json=body, headers={
        "Content-Type": "application/json",
        "Origin": "https://www.bezrealitky.cz",
        "Referer": "https://www.bezrealitky.cz/",
    })
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code}")
    return r.json()


def _scrape_graphql(max_pages):
    fields = FIELDS_FULL
    for page in range(max_pages):
        data = _query(fields, page * PER_PAGE)
        if data.get("errors") and fields == FIELDS_FULL:
            fields = FIELDS_MIN          # drop the optional fields and retry
            data = _query(fields, page * PER_PAGE)
        if data.get("errors"):
            dump_debug("bezrealitky_graphql_error.json", data)
            raise RuntimeError(data["errors"][0].get("message", "GraphQL error"))
        if page == 0:
            dump_debug("bezrealitky_api_page1.json", data)

        block = (data.get("data") or {}).get("listAdverts") or {}
        items = block.get("list") or []
        print(f"  bezrealitky page {page + 1}: {len(items)} listings "
              f"(site total: {block.get('totalCount', '?')})")
        if not items:
            break
        for a in items:
            yield _from_advert(a)
        if (page + 1) * PER_PAGE >= (block.get("totalCount") or 0):
            break


def _from_advert(a):
    layout = DISPOSITIONS.get(a.get("disposition"), parse_layout(str(a.get("disposition"))))
    address = a.get("address") or ""
    if isinstance(address, dict):
        address = ", ".join(str(v) for v in address.values() if v)
    gps = a.get("gps") or {}
    area = a.get("surface")
    title = f"Pronájem bytu {layout or ''} {area or '?'} m²".replace("  ", " ")
    return Listing(
        source="bezrealitky",
        id=str(a.get("id")),
        title=title,
        url=DETAIL + str(a.get("uri", a.get("id"))),
        price_czk=to_int(a.get("price")) or None,
        charges_czk=to_int(a.get("charges")),
        layout=layout,
        area_m2=float(area) if area else None,
        address=address,
        lat=gps.get("lat"), lon=gps.get("lng"),
        flatshare=a.get("roommate") if isinstance(a.get("roommate"), bool) else None,
    )


# ---------------------------------------------------------------- Plan B: HTML page

def _scrape_html(max_pages):
    seen = set()
    for page in range(1, max_pages + 1):
        r = get(SEARCH_PAGE, params={"page": page} if page > 1 else None)
        if r.status_code != 200:
            print(f"  bezrealitky search page {page}: HTTP {r.status_code}, stopping")
            break
        data = extract_next_data(r.text)
        if data is None:
            dump_debug(f"bezrealitky_page{page}.html", r.text)
            print("  couldn't find __NEXT_DATA__ on bezrealitky; run with --debug "
                  "and send me output/debug/")
            break
        if page == 1:
            dump_debug("bezrealitky_next_data_page1.json", data)

        found = 0
        for d in walk(data):
            # Apollo cache entries look like {"__typename": "Advert", "id": ..., "uri": ...}
            if d.get("__typename") == "Advert" and d.get("uri") and d.get("id") not in seen:
                seen.add(d["id"])
                # Apollo stores some fields with arguments in the key, e.g. 'address({"locale":"CS"})'
                fixed = dict(d)
                for k, v in d.items():
                    if k.startswith("address"):
                        fixed["address"] = v
                found += 1
                yield _from_advert(fixed)
        print(f"  bezrealitky page {page}: {found} listings")
        if found == 0:
            break
