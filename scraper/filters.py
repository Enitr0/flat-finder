"""
Your filters. Every listing, from every site, is already in the same Listing
format by the time it gets here, so each rule is written once.

check() returns None if the listing passes, or a short reason it was dropped.
"""

from districts import districts_of, district_from_gps, wanted


def check(lst, f):
    text = f"{lst.title} {lst.description} {lst.address}".lower()

    # 1. Not a normal long-term flat
    if f.get("exclude_junk"):
        title = lst.title.lower()
        if any(k in text for k in f["junk_keywords"]) or \
           any(k in title for k in f.get("junk_title_keywords", [])):
            return "junk (parking/short-term/office/wanted ad...)"

    # 2. Shared flats / single rooms
    if f["exclude_flatshare"]:
        if lst.flatshare or lst.layout == "pokoj":
            return "flatshare"
        if any(k in text for k in f["flatshare_keywords"]):
            return "flatshare"

    # 3. Price
    if lst.price_czk is None:
        return "no price"
    if lst.price_czk < f["min_price_czk"]:
        return "too cheap (likely not a flat)"
    if lst.total_czk > f["max_total_czk"]:
        return "too expensive"

    # 4. Layout
    if f["layouts"]:
        if lst.layout is None:
            if not f.get("keep_unknown_layout", True):
                return "unknown layout"
        elif lst.layout not in f["layouts"]:
            return "layout"

    # 5. Size
    if lst.area_m2 is None:
        if not f["keep_unknown_area"]:
            return "unknown area"
    elif lst.area_m2 < f["min_area_m2"]:
        return "too small"

    # 6. District
    if f["districts"]:
        found = districts_of(lst.address) or district_from_gps(lst.lat, lst.lon)
        if not found:
            if not f.get("keep_unknown_district", False):
                return "district unknown"
        elif not (found & wanted(f["districts"])):
            return "district"

    return None
