"""
Run:  python main.py            (normal)
      python main.py --debug    (also saves raw site responses to output/debug/)

Pipeline:  FETCH (each site) -> NORMALIZE (Listing) -> FILTER -> STORE (CSV + HTML) -> NOTIFY
"""

import sys
from collections import Counter

import common
import config
import filters
import notify
import report
from sites import sreality, bezrealitky, idnes, bazos

SITES = {"sreality": sreality, "bezrealitky": bezrealitky, "idnes": idnes, "bazos": bazos}


def main():
    common.DEBUG = "--debug" in sys.argv

    # 1+2. Fetch and normalize, site by site. One broken site shouldn't kill the run.
    everything = []
    for name in config.SITES:
        print(f"\n== {name} ==")
        try:
            got = SITES[name].scrape(config.MAX_PAGES)
            print(f"  -> {len(got)} listings downloaded")
            everything += got
        except Exception as e:
            print(f"  !! {name} failed completely: {e!r}")

    # Same listing can appear twice on one site across pages
    unique = {(l.source, l.id): l for l in everything}.values()

    # 3. Filter
    kept, dropped = [], Counter()
    for l in unique:
        reason = filters.check(l, config.FILTERS)
        if reason:
            dropped[reason] += 1
        else:
            kept.append(l)

    # 4. Store
    first_run = report.mark_new(kept)
    kept.sort(key=lambda l: (not l.is_new, l.total_czk))

    # 5. Notify (not on the first run, when everything is "new")
    new = [l for l in kept if l.is_new]
    if first_run:
        print("\nFirst run: saved everything as seen, no notifications this time.")
    else:
        notify.send(new)

    stats = (f"Downloaded {len(unique)} | kept {len(kept)} | dropped: "
             + ", ".join(f"{r} {n}" for r, n in dropped.most_common()))
    csv_path = report.save_csv(kept)
    html_path = report.save_html(kept, stats)

    print(f"\n{stats}")
    print(f"New since last run: {sum(l.is_new for l in kept)}")
    print(f"\nOpen the report:  {html_path}")
    print(f"Spreadsheet:      {csv_path}")
    for l in kept[:10]:
        flag = "NEW " if l.is_new else "    "
        print(f"  {flag}{l.total_czk:>6} Kč  {l.layout or '?':<10} "
              f"{(l.area_m2 or 0):>5.0f} m²  {l.address[:40]:<40}  {l.url}")


if __name__ == "__main__":
    main()
