# Prague flat scraper (Sreality + Bezrealitky)

Finds rental flats in Prague for one person (no flatshares, no single rooms),
filters them by your rules, and shows the new ones since your last run.

## Setup (WSL)

```bash
cd ~/listing-scraper
python3 -m venv .venv
source .venv/bin/activate
pip install requests beautifulsoup4
```

## Run

```bash
python main.py
```

Then open `output/report.html` in your browser. From WSL:
`explorer.exe output/report.html`

Run it once or twice a day. Listings you haven't seen before are marked NEW
and sorted to the top.

## Phone notifications (ntfy, free, no account)

1. Install the **ntfy** app on your phone.
2. Tap "+", subscribe to a topic name only you know, e.g. `enes-flats-x7k2q9`.
3. Put the same name in `config.py` -> `NOTIFY["ntfy_topic"]`.

Every new matching listing then pings your phone; tapping it opens the ad.
The first run never notifies (everything is "new" then).

## Run it automatically every 30 minutes

Windows Task Scheduler is the reliable way (WSL itself goes to sleep when
no terminal is open). In **PowerShell** (not WSL), once:

```powershell
schtasks /create /tn "FlatScraper" /sc minute /mo 30 /tr "wsl.exe -e /home/enitr/Scraper/listing-scraper/run.sh"
```

Stop it later with `schtasks /delete /tn "FlatScraper" /f`.
Logs go to `output/run.log`. The laptop has to be on (and awake) for it to run.

## Change what you're looking for

Edit `config.py`: max price, min size, layouts, districts, flatshare keywords.

## How it's built

```
main.py        FETCH -> NORMALIZE -> FILTER -> STORE
sites/         one module per site; each returns a list of Listing objects
  sreality.py      JSON API /api/v1/estates/search
  idnes.py         HTML (BeautifulSoup)
  bazos.py         HTML (BeautifulSoup)
  bezrealitky.py   Plan A: GraphQL API, Plan B: search page's __NEXT_DATA__
common.py      HTTP + delays, the Listing format, small parsers
filters.py     your rules, written once for all sites
report.py      CSV, HTML report, seen.json (what counts as "new")
notify.py      phone push via ntfy.sh
districts.py   address/PSČ/neighbourhood/GPS -> Praha N
run.sh         what the scheduler runs
```

## If a site breaks

Sites change their internals. Run `python main.py --debug`. Raw responses
get saved to `output/debug/`. Look there (or send them to Claude) to see what
changed.
