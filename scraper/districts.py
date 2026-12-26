"""
Work out which Prague district ("Praha 1".."Praha 22") an address is in.

Addresses come in all shapes: "Korunní, Praha 2 - Vinohrady", "Praha - Žižkov",
"Praha 3, 130 00", "Smíchov". We try three things, in order:
  1. an explicit "Praha N"
  2. the postal code (PSČ): 110 xx -> Praha 1, 120 xx -> Praha 2 ... 100 xx -> Praha 10
  3. the neighbourhood name

Returns a SET of district numbers, because some neighbourhoods are split
(Vinohrady is partly Praha 2, 3 and 10). Empty set = couldn't tell.
"""

import re
import unicodedata

_PRAHA_N = re.compile(r"praha[\s\-–]*(\d{1,2})(?!\d)")
_PSC = re.compile(r"(?<!\d)1(\d)\d\s?\d{2}(?!\d)")

# Neighbourhood -> district numbers (old 1-10 numbering people actually use,
# plus the newer ones for the outer areas). Written without diacritics.
NEIGHBOURHOODS = {
    "stare mesto": {1}, "josefov": {1}, "mala strana": {1}, "hradcany": {1, 6},
    "nove mesto": {1, 2}, "vysehrad": {2}, "vinohrady": {2, 3, 10}, "nusle": {2, 4},
    "zizkov": {3}, "jarov": {3},
    "pankrac": {4}, "michle": {4, 10}, "podoli": {4}, "branik": {4}, "krc": {4},
    "lhotka": {4}, "hodkovicky": {4}, "kunratice": {4}, "chodov": {11}, "haje": {11},
    "modrany": {12}, "kamyk": {12},
    "smichov": {5}, "kosire": {5}, "motol": {5}, "jinonice": {5}, "radlice": {5},
    "hlubocepy": {5}, "barrandov": {5}, "zlichov": {5}, "stodulky": {13},
    "dejvice": {6}, "bubenec": {6, 7}, "brevnov": {6}, "stresovice": {6},
    "veleslavin": {6}, "vokovice": {6}, "liboc": {6}, "ruzyne": {6}, "petriny": {6},
    "suchdol": {6}, "repy": {17},
    "holesovice": {7}, "letna": {7}, "troja": {7, 8},
    "karlin": {8}, "liben": {8}, "kobylisy": {8}, "bohnice": {8}, "cimice": {8},
    "vysocany": {9}, "prosek": {9}, "hloubetin": {14}, "letnany": {18},
    "vrsovice": {10}, "strasnice": {10}, "zabehlice": {10}, "malesice": {10},
}


def _plain(text):
    t = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def districts_of(address):
    if not address:
        return set()
    t = _plain(address)

    found = {int(n) for n in _PRAHA_N.findall(t)}
    if found:
        return found

    for d in _PSC.findall(t):
        return {10 if d == "0" else int(d)}

    found = set()
    for name, nums in NEIGHBOURHOODS.items():
        if name in t:
            found |= nums
    return found


# Rough centres of Praha 1-10. Used only when the address text gives nothing
# but the site gave GPS. Nearest centre wins; borders are approximate.
_CENTRES = {
    1: (50.087, 14.420), 2: (50.073, 14.432), 3: (50.084, 14.462), 4: (50.035, 14.445),
    5: (50.062, 14.390), 6: (50.100, 14.365), 7: (50.104, 14.436), 8: (50.120, 14.462),
    9: (50.110, 14.512), 10: (50.068, 14.487),
}


def district_from_gps(lat, lon):
    if lat is None or lon is None:
        return set()
    # ~km distance (good enough at Prague's latitude)
    dist = {d: ((lat - a) * 111) ** 2 + ((lon - b) * 71) ** 2 for d, (a, b) in _CENTRES.items()}
    best = min(dist, key=dist.get)
    if dist[best] > 4.5 ** 2:     # further than ~4.5 km from any centre: outer Prague, don't guess
        return set()
    return {best}


def wanted(district_names):
    """["Praha 1", "Praha 7"] -> {1, 7}"""
    out = set()
    for d in district_names:
        m = re.search(r"\d+", d)
        if m:
            out.add(int(m.group()))
    return out
