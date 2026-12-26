"""
Bazoš Reality (reality.bazos.cz) — "pronajmu byt" (flats offered for rent).

Plain old HTML. Lots of private landlords, but also lots of junk, so the
junk/flatshare filters matter most here. Each ad looks roughly like:

  <div class="inzeraty inzeratyflex">
    <h2 class="nadpis"><a href="/inzerat/123456/pronajem-bytu-1kk.php">Pronájem bytu 1+kk</a></h2>
    <div class="popis">description text...</div>
    <div class="inzeratycena"><b>13 500 Kč</b></div>
    <div class="inzeratylok">Praha 3<br>130 00</div>

Search = Prague postal code + radius; pages go /pronajmu/byt/, /pronajmu/byt/20/, /40/...
"""

from urllib.parse import urljoin

from bs4 import BeautifulSoup

from common import Listing, get, dump_debug, parse_layout, parse_area, to_int

BASE = "https://reality.bazos.cz"
PARAMS = {"hlokalita": "12000", "humkreis": "8"}   # 8 km around Praha 2
PER_PAGE = 20


def scrape(max_pages):
    out, seen = [], set()
    for page in range(max_pages):
        path = "/pronajmu/byt/" + (f"{page * PER_PAGE}/" if page else "")
        r = get(BASE + path, params=PARAMS)
        if r.status_code != 200:
            print(f"  bazos page {page + 1}: HTTP {r.status_code}, stopping")
            break
        if page == 0:
            dump_debug("bazos_page1.html", r.text)

        found = 0
        for lst in _parse(r.text):
            if lst.id not in seen:
                seen.add(lst.id)
                out.append(lst)
                found += 1
        print(f"  bazos page {page + 1}: {found} listings")
        if found == 0:
            break
    return out


def _text(el):
    return el.get_text(" ", strip=True) if el else ""


def _parse(html):
    soup = BeautifulSoup(html, "html.parser")
    for ad in soup.select("div.inzeraty"):
        link = ad.select_one("h2.nadpis a") or ad.select_one('a[href*="/inzerat/"]')
        if not link or "/inzerat/" not in link.get("href", ""):
            continue
        url = urljoin(BASE, link["href"])
        title = _text(link)
        desc = _text(ad.select_one(".popis"))
        price_txt = _text(ad.select_one(".inzeratycena"))
        loc = _text(ad.select_one(".inzeratylok"))
        listing_id = link["href"].split("/inzerat/")[1].split("/")[0]
        both = f"{title} {desc}"

        price = to_int(price_txt) if "Kč" in price_txt else None   # "Dohodou" -> None
        yield Listing(
            source="bazos",
            id=listing_id,
            title=title,
            url=url,
            price_czk=price,
            layout=parse_layout(both),
            area_m2=parse_area(both),
            address=loc,
            description=desc,
        )
