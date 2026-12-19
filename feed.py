"""RSS feed of the biggest upcoming matches (feed.xml), built by build_pages.py.

Free auto-posting tools (rss.app, IFTTT, Hootsuite and similar) can watch this feed and
post each new match to Telegram, Facebook or X. Each match keeps the same guid, so a
tool posts it once. Every item carries the 18+ safer-gambling line.
"""
from datetime import timedelta
from email.utils import format_datetime

FOOT = "18+ | Please gamble responsibly"
PRIORITY = ["soccer_epl", "soccer_uefa_champs_league", "soccer_spain_la_liga", "soccer_efl_champ",
            "soccer_italy_serie_a", "soccer_germany_bundesliga", "soccer_france_ligue_one"]
SHORT = {"Manchester United": "Man Utd", "Manchester City": "Man City", "Wolverhampton Wanderers": "Wolves",
         "Brighton and Hove Albion": "Brighton", "Tottenham Hotspur": "Spurs", "Nottingham Forest": "Nott'm Forest",
         "Paris Saint Germain": "PSG", "Borussia Dortmund": "Dortmund"}
DAYS = 3      # matches kicking off within this many days
LIMIT = 12    # most items in the feed


def short(name):
    for long, s in SHORT.items():
        name = name.replace(long, s)
    return name


def item_text(bp, a):
    h, aw = short(a["names"][0]), short(a["names"][2])
    lines = [f"{h} v {aw}, {bp.when(a['kickoff'])}: best odds right now", ""]
    for label, b in zip((h, "Draw", aw), a["best"]):
        lines.append(f"{label} {b['price']:.2f} ({b['books'][0]['title']})")
    lines += ["", f"All {len(a['books'])} bookmakers compared. Odds at time of update; prices move.", FOOT]
    return "\n".join(lines)


def build(bp, out_dir, by_league):
    end = bp.NOW + timedelta(days=DAYS)
    rank = {k: n for n, k in enumerate(PRIORITY)}
    games = [(league, a) for league, items in by_league for a in items if bp.NOW < a["kickoff"] <= end]
    games.sort(key=lambda g: (rank.get(g[0]["key"], 99), -len(g[1]["books"]), g[1]["kickoff"]))
    games = sorted(games[:LIMIT], key=lambda g: g[1]["kickoff"])
    now = format_datetime(bp.NOW)
    items = []
    for league, a in games:
        url = f"{bp.SITE_URL}match/{a['slug']}.html"
        title = f"{league['name']}: {short(a['names'][0])} v {short(a['names'][2])} best odds"
        items.append(
            "    <item>\n"
            f"      <title>{bp.esc(title)}</title>\n"
            f"      <link>{bp.esc(url)}</link>\n"
            f'      <guid isPermaLink="true">{bp.esc(url)}</guid>\n'
            f"      <pubDate>{now}</pubDate>\n"
            f"      <description>{bp.esc(item_text(bp, a))}</description>\n"
            "    </item>")
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{bp.esc(bp.SITE_NAME)}: best football odds for upcoming matches</title>
    <link>{bp.esc(bp.SITE_URL)}</link>
    <atom:link href="{bp.esc(bp.SITE_URL)}feed.xml" rel="self" type="application/rss+xml"/>
    <description>The best UK bookmaker and exchange prices for the biggest football matches in the next few days. 18+ only. Please gamble responsibly.</description>
    <language>en-gb</language>
    <lastBuildDate>{now}</lastBuildDate>
{chr(10).join(items)}
  </channel>
</rss>
"""
    (out_dir / "feed.xml").write_text(xml, encoding="utf-8")
    return len(items)
