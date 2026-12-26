"""
Saving results:
  - output/matches.csv     every listing that passed your filters
  - output/report.html     same thing, clickable, NEW ones on top and highlighted
  - output/seen.json       ids from previous runs, so we know what's new
"""

import csv
import html
import json
import os
from datetime import datetime

import config


def _path(name):
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    return os.path.join(config.OUTPUT_DIR, name)


def mark_new(listings):
    """Flag listings not seen in earlier runs. Returns True on the very first run."""
    p = _path("seen.json")
    seen = set()
    first_run = not os.path.exists(p)
    if not first_run:
        with open(p, encoding="utf-8") as f:
            seen = set(json.load(f))
    for l in listings:
        l.is_new = f"{l.source}:{l.id}" not in seen
    seen |= {f"{l.source}:{l.id}" for l in listings}
    with open(p, "w", encoding="utf-8") as f:
        json.dump(sorted(seen), f)
    return first_run


def save_csv(listings):
    p = _path("matches.csv")
    rows = [l.to_row() for l in listings]
    if not rows:
        open(p, "w").close()
        return p
    with open(p, "w", newline="", encoding="utf-8-sig") as f:   # -sig = Excel shows č/ř right
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return p


def save_html(listings, stats):
    p = _path("report.html")
    rows = []
    for l in listings:
        e = html.escape
        rows.append(f"""
<tr class="{'new' if l.is_new else ''}">
  <td>{'NEW' if l.is_new else ''}</td>
  <td><a href="{e(l.url)}" target="_blank">{e(l.title)}</a></td>
  <td>{e(l.layout or '?')}</td>
  <td class="n">{l.area_m2 or '?'}</td>
  <td class="n"><b>{_czk(l.total_czk)}</b>{f'<br><small>{_czk(l.price_czk)} + {_czk(l.charges_czk)}</small>' if l.charges_czk else ''}</td>
  <td class="n">{l.price_per_m2 or ''}</td>
  <td>{e(l.address)}</td>
  <td>{e(l.source)}</td>
</tr>""")
    new_count = sum(l.is_new for l in listings)
    page = f"""<!DOCTYPE html><html lang="cs"><head><meta charset="utf-8">
<title>Flats — {datetime.now():%d.%m.%Y %H:%M}</title>
<style>
 body {{ font-family: system-ui, sans-serif; margin: 2rem; color: #222; }}
 table {{ border-collapse: collapse; width: 100%; font-size: 14px; }}
 th, td {{ padding: 6px 10px; border-bottom: 1px solid #e5e5e5; text-align: left; vertical-align: top; }}
 th {{ background: #f6f6f6; position: sticky; top: 0; }}
 td.n {{ text-align: right; white-space: nowrap; }}
 tr.new {{ background: #fffbe6; }}
 tr.new td:first-child {{ color: #b7791f; font-weight: 600; }}
 a {{ color: #1a56db; text-decoration: none; }} a:hover {{ text-decoration: underline; }}
 .stats {{ color: #666; margin-bottom: 1rem; }}
</style></head><body>
<h1>{len(listings)} flats match ({new_count} new)</h1>
<p class="stats">{html.escape(stats)}</p>
<table><thead><tr><th></th><th>Listing</th><th>Layout</th><th>m²</th>
<th>Kč / month</th><th>Kč/m²</th><th>Address</th><th>Site</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></body></html>"""
    with open(p, "w", encoding="utf-8") as f:
        f.write(page)
    return p


def _czk(n):
    return f"{n:,}".replace(",", " ") if n is not None else "?"
