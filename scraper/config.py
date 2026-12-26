"""
Your settings live here. Edit this file, not the code.

The scraper downloads Prague RENTAL FLATS broadly from each site,
then YOUR filters below decide what's worth showing.
"""

FILTERS = {
    # Total monthly cost = rent + charges/fees (when the site lists them).
    "max_total_czk": 14000,
    "min_price_czk": 4000,          # drops "price on request" / parking spots / per-night prices
    "min_area_m2": 1,

    # Allowed layouts. Remove what you don't want.
    # Listings where no layout could be read (common on Bazoš) are kept.
    "layouts": ["garsoniera", "1+kk", "1+1", "2+kk", "2+1"],
    "keep_unknown_layout": True,

    # Throw out shared flats / single rooms.
    # Matched (case-insensitive) against title + description + address:
    "exclude_flatshare": True,
    "flatshare_keywords": [
        "spolubydl",        # spolubydlení, spolubydlící
        "pokoj v bytě", "pokoje v bytě", "pronájem pokoje", "pronajmu pokoj",
        "volný pokoj", "lůžko",
        "flatshare", "flat share", "room in", "shared flat", "roommate", "room for rent",
    ],

    # Throw out things that aren't a normal flat to live in long-term.
    "exclude_junk": True,
    # ...anywhere in the ad:
    "junk_keywords": [
        "krátkodob", "short-term", "short term", "airbnb", "za noc", "/noc",
        "ubytovna", "hostel", "dělníky", "pro pracovníky",
        "hledám byt", "hledám pronájem", "sháním",      # people LOOKING for a flat (Bazoš)
    ],
    # ...in the TITLE only (these words also appear in normal ads, e.g. "sklep included"):
    "junk_title_keywords": [
        "parkovací", "garáž", "stání", "sklep", "kancelář", "nebytov",
        "obchodní", "sklad", "ateliér", "chata", "chalupa",
    ],

    # Only these Prague districts. Empty list = all of Prague.
    # Matched by "Praha N" in the address, the postal code (PSČ),
    # or the neighbourhood name (Žižkov, Smíchov, Dejvice...).
    "districts": ["Praha 1", "Praha 2", "Praha 3", "Praha 4", "Praha 5", "Praha 6", "Praha 7"],
    # If the district can't be worked out from the address, keep the listing?
    "keep_unknown_district": False,

    "keep_unknown_area": True,
}

# How many result pages to read per site at most.
MAX_PAGES = 25

# Seconds to wait between requests. Be polite; don't lower this much.
REQUEST_DELAY = 2.0

# Which sites to run.
SITES = ["sreality", "bezrealitky", "idnes", "bazos"]

# Phone notifications for new listings (see notify.py for the 2-minute setup).
NOTIFY = {
    "ntfy_topic": "",        # e.g. "enes-flats-x7k2q9" - empty = notifications off
    "max_per_run": 10,       # more than this -> one summary notification instead
}

# Output folder (CSV, HTML report, memory of already-seen listings).
OUTPUT_DIR = "output"
