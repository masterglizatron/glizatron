"""Fetch odds for the leagues in config.js and save them to data/<league>.json.

The workflow runs this every hour, but it only spends API credits when it's worth it:
  * Daily refresh: every league once a day (in the BASE_HOUR run, or whenever a
    league's odds are more than 26 hours old).
  * Matchday refresh: a league with a match kicking off in the next 3 hours is
    refreshed about once an hour, so prices are freshest when people bet.
    These extra refreshes are capped at WEEKLY_EXTRA credits in any 7 days and stop
    if fewer than FLOOR credits are left, so the free plan (500 a month) never runs out.
Each league request costs 1 credit (1 market x 1 region); a league with no matches costs 0.

    Windows PowerShell:  $env:ODDS_API_KEY="your-key"; py fetch_odds.py
    macOS / Linux:       ODDS_API_KEY=your-key python3 fetch_odds.py
    Add FETCH_ALL=1 to refresh every league now.

Uses only the Python standard library.
"""
import calendar
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE_HOUR = 8         # UTC hour of the daily refresh of every league
SOON_HOURS = 3        # matchday refresh when a match kicks off within this many hours
MIN_GAP_HOURS = 0.9   # don't refresh one league more than about once an hour
WEEKLY_EXTRA = 55     # matchday credits allowed in any 7 days (31 x 7 daily + ~275 extra < 500)
FLOOR = 40            # never spend matchday credits below this many left

HERE = Path(__file__).resolve().parent
key = os.environ.get("ODDS_API_KEY")
if not key:
    sys.exit("Set the ODDS_API_KEY environment variable first.")
force = os.environ.get("FETCH_ALL") == "1"

config = (HERE / "config.js").read_text(encoding="utf-8")
region = re.search(r'region:\s*"([^"]+)"', config).group(1)
leagues = re.findall(r'\{\s*key:\s*"([^"]+)",\s*name:\s*"([^"]+)"', config)
_ex = re.search(r'excludedBookmakers:\s*\[(.*?)\]', config, re.S)
EXCLUDED = set(re.findall(r'"([^"]+)"', _ex.group(1))) if _ex else set()


def drop_excluded(events):
    """Remove bookmakers we don't show (no affiliate programme), so they never reach the site."""
    for ev in events:
        ev["bookmakers"] = [b for b in ev.get("bookmakers", []) if b.get("key") not in EXCLUDED]
    return events

out = HERE / "data"
out.mkdir(exist_ok=True)
meta_path = out / "_meta.json"
try:
    meta = json.loads(meta_path.read_text())
except Exception:
    meta = {}
now = time.time()
today = time.strftime("%Y-%m-%d", time.gmtime(now))
week = {time.strftime("%Y-%m-%d", time.gmtime(now - d * 86400)) for d in range(7)}
extra_log = {d: n for d, n in meta.get("extra", {}).items() if d in week}
extra_week = sum(extra_log.values())
remaining = meta.get("remaining")
utc_hour = time.gmtime(now).tm_hour


def kickoff(ev):
    return calendar.timegm(time.strptime(ev["commence_time"][:19], "%Y-%m-%dT%H:%M:%S"))


fetched_any = daily_any = kicked_off = False
for league_key, name in leagues:
    path = out / f"{league_key}.json"
    prev = {}
    if path.exists():
        try:
            prev = json.loads(path.read_text())
        except ValueError:
            prev = {}
    prev_events = prev.get("events", [])
    age_h = (now - prev["fetched"] / 1000) / 3600 if prev.get("fetched") else 1e9
    starts = [kickoff(ev) - now for ev in prev_events if ev.get("commence_time")]
    if any(-70 * 60 < s <= 0 for s in starts):
        kicked_off = True  # republish so a match that has started drops off the site
    daily = force or age_h >= 26 or (utc_hour == BASE_HOUR and age_h >= 3)
    soon = any(0 < s <= SOON_HOURS * 3600 for s in starts)
    if not daily:
        if not soon or age_h < MIN_GAP_HOURS:
            continue
        if extra_week >= WEEKLY_EXTRA or (remaining is not None and remaining < FLOOR):
            print(f"{name}: matchday refresh skipped to save credits ({extra_week} used this week, {remaining} left)")
            continue

    query = urllib.parse.urlencode({"apiKey": key, "regions": region, "markets": "h2h", "oddsFormat": "decimal",
                                   "includeLinks": "true"})  # bookmaker bet-slip links; no extra credits
    url = f"https://api.the-odds-api.com/v4/sports/{league_key}/odds/?{query}"
    try:
        with urllib.request.urlopen(url, timeout=30) as res:
            events = json.load(res)
            left = res.headers.get("x-requests-remaining")
    except urllib.error.HTTPError as e:
        print(f"{name}: HTTP {e.code} {e.read().decode(errors='replace')}")
        continue
    if left is not None:
        try:
            remaining = int(float(left))
        except ValueError:
            pass
    if not daily and events:
        extra_week += 1
        extra_log[today] = extra_log.get(today, 0) + 1
    # Keep the first price we ever saw for each selection, so the site can show odds movement.
    seen = {}
    for ev in prev_events:
        for b in ev.get("bookmakers", []):
            for m in b.get("markets", []):
                for o in m.get("outcomes", []):
                    if "open_price" in o:
                        seen[f'{ev["id"]}|{b["key"]}|{m["key"]}|{o["name"]}'] = o["open_price"]
    for ev in events:
        for b in ev.get("bookmakers", []):
            for m in b.get("markets", []):
                for o in m.get("outcomes", []):
                    o["open_price"] = seen.get(f'{ev["id"]}|{b["key"]}|{m["key"]}|{o["name"]}', o["price"])
    path.write_text(json.dumps({"fetched": int(time.time() * 1000), "events": drop_excluded(events)}))
    fetched_any = True
    daily_any = daily_any or daily
    print(f"{name}: {len(events)} matches ({'daily' if daily else 'matchday'} refresh), {left} credits left")

# Settle Bet of the Weekend picks (data/picks.json, written by weekend.py) from the scores feed.
# Checked from 2.5 hours after kick-off, then every 3 hours; 2 credits a check, usually one check a week.
# A match with no result after 7 days (postponed or abandoned) is recorded as void.
settled_any = False
picks_path = out / "picks.json"
try:
    picks = json.loads(picks_path.read_text(encoding="utf-8"))
except Exception:
    picks = {}
for p in picks.get("picks", []):
    if p.get("result"):
        continue
    since = now - kickoff({"commence_time": p["kickoff"]})
    if since > 7 * 86400:
        p.update(result="void", note="No result found")
        settled_any = True
        continue
    if since < 2.5 * 3600 or since > 3 * 86400 or now - p.get("checked", 0) < 3 * 3600:
        continue
    p["checked"] = int(now)
    query = urllib.parse.urlencode({"apiKey": key, "daysFrom": 3, "eventIds": p["event_id"]})
    try:
        with urllib.request.urlopen(f"https://api.the-odds-api.com/v4/sports/{p['sport']}/scores/?{query}", timeout=30) as res:
            games = json.load(res)
            left = res.headers.get("x-requests-remaining")
        if left is not None:
            remaining = int(float(left))
    except (urllib.error.URLError, ValueError) as e:
        print(f"Result check for {p['selection']} failed: {e}")
        continue
    for g in games:
        if g.get("id") != p["event_id"] or not g.get("completed") or not g.get("scores"):
            continue
        try:
            s = {x["name"]: int(x["score"]) for x in g["scores"]}
            h, a = s[p["home"]], s[p["away"]]
        except (KeyError, ValueError, TypeError):
            continue
        outcome = 0 if h > a else 1 if h == a else 2
        p.update(score=f"{h}-{a}", result="won" if outcome == p["sel"] else "lost")
        settled_any = True
        print(f"Bet of the Weekend settled: {p['selection']} {p['result']} ({p['score']})")
if picks.get("picks"):
    picks_path.write_text(json.dumps(picks, indent=1) + "\n", encoding="utf-8")

meta_path.write_text(json.dumps({"remaining": remaining, "extra": extra_log}, indent=1) + "\n")
if not fetched_any:
    print("Nothing needed refreshing this hour.")
gh_out = os.environ.get("GITHUB_OUTPUT")
if gh_out:
    with open(gh_out, "a") as f:
        f.write(f"publish={'true' if fetched_any or kicked_off or settled_any else 'false'}\n")
        f.write(f"daily={'true' if daily_any else 'false'}\n")
