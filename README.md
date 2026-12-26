# Flat Finder Praha

A phone app that shows new Prague rental flats from **Sreality, Bezrealitky,
iDNES Reality and Bazoš**. Every morning, GitHub scans the sites. The app
shows what's new, and you set your filters inside the app.

```
GitHub Actions (daily 05:17)            GitHub Pages                Your phone
scraper/cloud.py  ── writes ──>  docs/data/listings.json  <── reads ──  docs/index.html (installed app)
```

## One-time setup

1. **Turn on the app hosting:** repo **Settings → Pages**, then under "Build and deployment" choose
   *Deploy from a branch*, branch **main**, folder **/docs**, and **Save**.
   After about a minute it shows the address: `https://<your-username>.github.io/flat-finder/`
2. **Run the first scan:** go to the **Actions** tab, open **Daily flat scan**, click **Run workflow**.
   It takes about 5–10 minutes. Then it runs by itself every day.
3. **Install on your phone (Android, Chrome):** open the Pages address, then **⋮ menu → Add to Home screen / Install app**.

## Using the app

- **New**: listings you haven't seen yet. Opening, hiding, or "Mark all as seen" clears them.
- **All**: everything that matches your filters. **★ Starred**: the ones you're keeping an eye on.
- **Filters** (saved on the phone): max price (with or without fees), min size, layouts, districts, sites,
  hide shared flats / junk.
- ✕ hides a listing you don't want. "Show listings I hid" in Filters brings them back.

## Scan more or less often

Edit the `cron:` line in `.github/workflows/scrape.yml`. Times are in UTC.
For example, `"17 4,16 * * *"` scans twice a day.

## If a site shows "failed"

The site blocked the scan or changed its layout. The app keeps that site's listings from the
previous scan, so nothing disappears. Check the run log in **Actions** to see what went wrong.

## Run the scraper on your own computer

```bash
cd scraper
python3 -m venv .venv && source .venv/bin/activate
pip install -r ../requirements.txt
python main.py              # the old local version: CSV + HTML report, filters in config.py
python cloud.py --out ../docs/data/listings.json   # what GitHub runs
```
