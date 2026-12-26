"""
Push a phone notification for every NEW listing, via ntfy.sh.

ntfy is free and needs no account:
  1. Install the "ntfy" app (Android / iPhone).
  2. In the app, subscribe to a topic name only you know, e.g. "enes-flats-x7k2q9".
     Anyone who knows the name can read it, so make it hard to guess.
  3. Put the same name in config.py -> NOTIFY["ntfy_topic"].

Tapping a notification opens the listing.
"""

import requests

import config


def send(listings):
    topic = config.NOTIFY.get("ntfy_topic")
    if not topic or not listings:
        return

    limit = config.NOTIFY.get("max_per_run", 10)
    to_send = listings[:limit]
    for l in to_send:
        size = f"{l.area_m2:.0f} m²" if l.area_m2 else "? m²"
        fees = f" (+{l.charges_czk:,} fees)".replace(",", " ") if l.charges_czk else ""
        _push(topic,
              title=f"{_czk(l.total_czk)} Kč · {l.layout or '?'} · {size}",
              message=f"{l.address or 'Praha'}{fees}\n{l.source}",
              click=l.url)

    if len(listings) > limit:
        _push(topic,
              title=f"+{len(listings) - limit} more new flats",
              message="Open output/report.html to see all of them.",
              click=None)


def _push(topic, title, message, click):
    # JSON publishing, so Czech characters in the title work.
    body = {"topic": topic, "title": title, "message": message, "tags": ["house"]}
    if click:
        body["click"] = click
    try:
        requests.post("https://ntfy.sh/", json=body, timeout=10)
    except requests.RequestException as e:
        print(f"  (notification failed: {e})")


def _czk(n):
    return f"{n:,}".replace(",", " ") if n is not None else "?"
