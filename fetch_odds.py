"""Fetch odds for every league in config.js and save them to data/<league>.json.

Run it on a schedule so your API key never reaches visitors' browsers and every
visitor shares the same few API requests. Each run costs one request per league.

    Windows PowerShell:  $env:ODDS_API_KEY="your-key"; py fetch_odds.py
    macOS / Linux:       ODDS_API_KEY=your-key python3 fetch_odds.py

Uses only the Python standard library.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
key = os.environ.get("ODDS_API_KEY")
if not key:
    sys.exit("Set the ODDS_API_KEY environment variable first.")

config = (HERE / "config.js").read_text(encoding="utf-8")
region = re.search(r'region:\s*"([^"]+)"', config).group(1)
leagues = re.findall(r'\{\s*key:\s*"([^"]+)",\s*name:\s*"([^"]+)"', config)

out = HERE / "data"
out.mkdir(exist_ok=True)
for league_key, name in leagues:
    query = urllib.parse.urlencode({"apiKey": key, "regions": region, "markets": "h2h", "oddsFormat": "decimal"})
    url = f"https://api.the-odds-api.com/v4/sports/{league_key}/odds/?{query}"
    try:
        with urllib.request.urlopen(url, timeout=30) as res:
            events = json.load(res)
            left = res.headers.get("x-requests-remaining")
    except urllib.error.HTTPError as e:
        print(f"{name}: HTTP {e.code} {e.read().decode(errors='replace')}")
        continue
    # Keep the first price we ever saw for each selection, so the site can show odds movement.
    path = out / f"{league_key}.json"
    seen = {}
    if path.exists():
        try:
            for ev in json.loads(path.read_text())["events"]:
                for b in ev.get("bookmakers", []):
                    for m in b.get("markets", []):
                        for o in m.get("outcomes", []):
                            if "open_price" in o:
                                seen[f'{ev["id"]}|{b["key"]}|{m["key"]}|{o["name"]}'] = o["open_price"]
        except (ValueError, KeyError):
            pass
    for ev in events:
        for b in ev.get("bookmakers", []):
            for m in b.get("markets", []):
                for o in m.get("outcomes", []):
                    o["open_price"] = seen.get(f'{ev["id"]}|{b["key"]}|{m["key"]}|{o["name"]}', o["price"])
    path.write_text(json.dumps({"fetched": int(time.time() * 1000), "events": events}))
    print(f"{name}: {len(events)} matches, {left} requests left")
