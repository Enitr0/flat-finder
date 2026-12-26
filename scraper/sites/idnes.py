"""
iDNES Reality (reality.idnes.cz) — Prague flats for rent.

Classic server-rendered HTML: every listing is already in the page, so we
parse it with BeautifulSoup. Each result card looks roughly like:

  <div class="c-products__item">
    <a class="c-products__link" href="/detail/pronajem/byt/praha-2-.../abc123/">
    <h2 class="c-products__title">pronájem bytu 2+kk 54 m²</h2>
    <p class="c-products__price">15 000 Kč/měsíc</p>
    <p class="c-products__info">Korunní, Praha 2 - Vinohrady</p>
"""

from urllib.parse import urljoin

from bs4 import BeautifulSoup

from common import Listing, get, dump_debug, parse_layout, parse_area, to_int

BASE = "https://reality.idnes.cz"
SEARCH = BASE + "/s/pronajem/byty/praha/"


def scrape(max_pages):
    out, seen = [], set()
    for page in range(max_pages):
        r = get(SEARCH, params={"page": page} if page else None)
        if r.status_code != 200:
            print(f"  idnes page {page + 1}: HTTP {r.status_code}, stopping")
            break
        if page == 0:
            dump_debug("idnes_page1.html", r.text)

        found = 0
        for lst in _parse(r.text):
            if lst.id not in seen:
                seen.add(lst.id)
                out.append(lst)
                found += 1
        print(f"  idnes page {page + 1}: {found} listings")
        if found == 0:
            break
    return out


def _text(el):
    return el.get_text(" ", strip=True) if el else ""


def _parse(html):
    soup = BeautifulSoup(html, "html.parser")
    cards = soup.select("div.c-products__item")
    if not cards:   # layout changed? fall back to any link to a rental-flat detail page
        cards = [a.find_parent(["div", "article", "li"]) or a
                 for a in soup.select('a[href*="/detail/pronajem/byt"]')]

    for card in cards:
        link = card if card.name == "a" else (
            card.select_one("a.c-products__link") or card.select_one('a[href*="/detail/"]'))
        if not link or not link.get("href"):
            continue          # ad banners etc.
        url = urljoin(BASE, link["href"])
        title = _text(card.select_one(".c-products__title")) or _text(link)
        price_txt = _text(card.select_one(".c-products__price"))
        address = _text(card.select_one(".c-products__info"))
        listing_id = url.rstrip("/").split("/")[-1]

        yield Listing(
            source="idnes",
            id=listing_id,
            title=title,
            url=url,
            price_czk=to_int(price_txt.split("Kč")[0]) if "Kč" in price_txt else None,
            layout=parse_layout(title),
            area_m2=parse_area(title),
            address=address,
            flatshare=True if parse_layout(title) == "pokoj" else None,
            description=price_txt,   # e.g. "+ poplatky" / "za noc" gets caught by filters
        )
