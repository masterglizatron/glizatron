"""Write ready-to-post social media drafts from the live odds.

Usage:  python make_posts.py <output folder> [days ahead, default 4]

Reads the published odds (SITE_URL/data/*.json), picks the biggest upcoming games,
and writes one Markdown file of posts: best prices per match, a value watch and any
sure bets. Every post fits X's 280-character limit (links count as 23) and carries
18+ and a safer-gambling line. Check each post against the rules in Marketing Plan.md.
"""
import json
import sys
import urllib.request
from datetime import timedelta
from pathlib import Path

import build_pages as bp

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
DAYS = int(sys.argv[2]) if len(sys.argv) > 2 else 4
FOOT = "18+ | Please gamble responsibly"
PRIORITY = ["soccer_epl", "soccer_uefa_champs_league", "soccer_spain_la_liga", "soccer_efl_champ",
            "soccer_italy_serie_a", "soccer_germany_bundesliga", "soccer_france_ligue_one"]
BANNED = ("guarantee", "risk-free", "risk free", "lock", "banker", "free money", "can't lose")


def x_len(text):
    """Length as X counts it: every link counts as 23 characters."""
    return sum(23 if w.startswith("http") else len(w) for w in text.split(" ")) + text.count(" ")


def fetch(league):
    url = f"{bp.SITE_URL}data/{league['key']}.json"
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def short(name):
    return (name.replace("Manchester United", "Man Utd").replace("Manchester City", "Man City")
                .replace("Wolverhampton Wanderers", "Wolves").replace("Brighton and Hove Albion", "Brighton")
                .replace("Tottenham Hotspur", "Spurs").replace("Nottingham Forest", "Nott'm Forest")
                .replace("Paris Saint Germain", "PSG").replace("Borussia Dortmund", "Dortmund"))


def match_post(a, league):
    h, aw = short(a["names"][0]), short(a["names"][2])
    url = f"{bp.SITE_URL}match/{a['slug']}.html"
    lines = [f"{h} v {aw}, {bp.when(a['kickoff'])}: best odds right now", ""]
    for label, b in zip((h, "Draw", aw), a["best"]):
        lines.append(f"{label} {b['price']:.2f} ({b['books'][0]['title']})")
    lines += ["", f"All {len(a['books'])} bookmakers compared: {url}", FOOT]
    text = "\n".join(lines)
    if x_len(text.replace("\n", " ")) > 280:  # drop bookmaker names if too long
        lines = [l.split(" (")[0] if l and l[0] != "" and "(" in l else l for l in lines]
        text = "\n".join(lines)
    return text


def value_post(values):
    lines = ["Prices above our fair-odds estimate right now. These are estimates, not tips: value bets still lose often.", ""]
    for a, i in values[:3]:
        b = a["best"][i]
        pick = short(a["names"][i]) if i != 1 else f"Draw ({short(a['names'][0])} v {short(a['names'][2])})"
        lines.append(f"{pick} {b['price']:.2f} at {b['books'][0]['title']}, about +{b['edge'] * 100:.0f}%")
    lines += ["", f"Full list: {bp.SITE_URL}", FOOT]
    return "\n".join(lines)


def sure_post(a):
    h, aw = short(a["names"][0]), short(a["names"][2])
    parts = [f"{lab} {b['price']:.2f} ({b['books'][0]['title']})" for lab, b in zip((h, "Draw", aw), a["best"])]
    head = f"{h} v {aw}: best prices add up to a {(1 / sum(1 / b['price'] for b in a['best']) - 1) * 100:.1f}% sure bet"
    text = "\n".join([head, *parts, "", "Prices move and stakes can be limited, so it can fail.",
                      f"{bp.SITE_URL}match/{a['slug']}.html", FOOT])
    if x_len(text.replace("\n", " ")) > 280:
        text = "\n".join([head, *(p.split(" (")[0] for p in parts), "", "Prices move and stakes can be limited, so it can fail.",
                          f"{bp.SITE_URL}match/{a['slug']}.html", FOOT])
    return text


def main():
    now, end = bp.NOW, bp.NOW + timedelta(days=DAYS)
    games, values, sures = [], [], []
    for league in bp.LEAGUES:
        try:
            data = fetch(league)
        except Exception as e:
            print("skipped", league["name"], e)
            continue
        for ev in data["events"]:
            t = bp.parse_time(ev["commence_time"])
            if not (now < t <= end):
                continue
            a = bp.analyse(ev)
            if not a:
                continue
            games.append((league, a))
            values += [(a, i) for i in range(3) if bp.is_value(a, i)]
            if sum(1 / b["price"] for b in a["best"]) < 1:
                sures.append(a)
    rank = {k: n for n, k in enumerate(PRIORITY)}
    games.sort(key=lambda g: (rank.get(g[0]["key"], 99), -len(g[1]["books"]), g[1]["kickoff"]))
    values.sort(key=lambda v: -v[0]["best"][v[1]]["edge"])

    posts = []
    for league, a in games[:5]:
        posts.append((f"{league['name']}: {a['names'][0]} v {a['names'][2]}", match_post(a, league)))
    if values:
        posts.append(("Value watch", value_post(values)))
    for a in sures[:1]:
        posts.append(("Sure bet", sure_post(a)))
    evergreen = [
        ("Guide: How odds work", "What do 5/2 and 3.50 actually mean, and how much does a £10 bet return?\nOur plain-English guide, with a free odds converter:", "how-odds-work.html"),
        ("Guide: Value betting", "A value bet isn't a tip that a team will win — it's a price set above the true fair probability.\nHow value betting actually works:", "guides/value-betting.html"),
        ("Guide: Accumulators", "Four teams at 2.00 in an acca pay 16.00, with a 1 in 16 chance if each is 50/50 — and bookmaker margins multiply too.\nHow accas really add up:", "guides/accumulators.html"),
        ("Calculator: Acca calculator", "Building a weekend acca? Check combined odds, void legs and implied win chance in seconds with our free calculator:", "calculators/acca-calculator.html"),
        ("Data: UK bookmaker margins", "Which UK bookmakers actually take the smallest cut on football odds?\nOur live margins table updates with every odds refresh:", "bookmaker-margins.html"),
        ("Calculator: No-vig fair odds", "Want to see how much margin a bookmaker is taking on a match?\nStrip out the overround with our free no-vig calculator:", "calculators/no-vig-calculator.html"),
        ("Guide: Cash out", "Cashing out a bet pays a second bookmaker margin on top of the first.\nHow bookmakers price cash out (with worked numbers):", "guides/cash-out.html"),
        ("Guide: Bet builders", "Why same-game bet builders don't simply multiply odds — and why their margins are usually much steeper than match odds:", "guides/bet-builders.html"),
        ("Guide: Lay betting", "How lay betting works on UK exchanges, how liability grows at bigger odds, and how commission affects returns:", "guides/lay-betting.html"),
        ("Calculator: Each-way", "Short-priced each-way picks can lose money even when they place.\nCheck win and place returns for any terms with our free calculator:", "calculators/each-way-calculator.html"),
        ("Calculator: Free bet lay", "Working out a qualifying bet or free bet lay stake on Smarkets, Matchbook or Betfair?\nFree SNR/SR lay calculator (commission included):", "calculators/free-bet-calculator.html"),
        ("Guide: Asian handicap", "Asian handicap -0.75 explained in one table: what you get back for a 1-goal win, a draw and a loss:", "guides/asian-handicap.html"),
    ]
    label, blurb, rel_url = evergreen[now.isocalendar()[1] % len(evergreen)]
    posts.append((f"{label} (any day)", f"{blurb}\n{bp.SITE_URL}{rel_url}\n{FOOT}"))

    stamp = now.strftime("%Y-%m-%d")
    out = [f"# Posts for {stamp}", "", "Back to [[Marketing Plan]]. Made from the live odds at "
           f"{bp.when(now)} UK time: **prices move, so check them before posting.** Tick off the rules checklist in [[Marketing Plan]] first.", ""]
    problems = 0
    for title, text in posts:
        n = x_len(text.replace("\n", " "))
        bad = [w for w in BANNED if w in text.lower()]
        problems += bool(bad) + (n > 280)
        out += [f"## {title}", f"*{n}/280 characters on X*" + (f" ⚠️ contains: {', '.join(bad)}" if bad else ""), "", "```", text, "```", ""]
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"Posts {stamp}.md"
    path.write_text("\n".join(out), encoding="utf-8")
    print(f"wrote {len(posts)} posts to {path} ({problems} problems)")


if __name__ == "__main__":
    main()
