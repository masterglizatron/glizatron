"""Big football days: one evergreen page each (boxing-day-odds.html, new-years-day-odds.html).

Each page lists every match on that UK date with the best price for each result, the day's value
bets, and a short FAQ. Pages are always published at the same address; before bookmakers price the
matches they say so, and after the day they point to the next big day. Built by build_pages.py.
"""
import json
from datetime import date, timedelta

import weekend

DAYS = [  # (file slug, name, month, day, blurb)
    ("boxing-day-odds", "Boxing Day", 12, 26,
     "Boxing Day is one of the busiest days of the football year, with a full Premier League and Championship programme."),
    ("new-years-day-odds", "New Year's Day", 1, 1,
     "New Year's Day brings another round of matches, often just a few days after the Boxing Day games."),
]
SOON_DAYS = 14  # show a home-page link this many days before the day


def next_date(today, month, day):
    d = date(today.year, month, day)
    # Keep showing this year's day until a week after it, then move on to next year.
    return d if today <= d + timedelta(days=7) else date(today.year + 1, month, day)


def build(bp, out_dir, by_league):
    """Write the pages that have matches (or were published before). Returns (sitemap urls, home links HTML)."""
    today = bp.uk_time(bp.NOW).date()
    urls, links = [], []
    plan = []
    for slug, name, m, d, blurb in DAYS:
        day = next_date(today, m, d)
        games = sorted(((lg, a) for lg, items in by_league for a in items if bp.uk_time(a["kickoff"]).date() == day),
                       key=lambda g: (g[1]["kickoff"], g[0]["name"]))
        plan.append((slug, name, day, blurb, games))
    for n, (slug, name, day, blurb, games) in enumerate(plan):
        # Always published at the same address, so search engines keep the page from year to year.
        nxt = next(((s, nm, dy) for s, nm, dy, _, g in plan[n + 1:] + plan[:n] if g), None)
        write_page(bp, out_dir, slug, name, day, blurb, games, today, nxt)
        urls.append(f"{bp.SITE_URL}{slug}.html")
        if games and 0 <= (day - today).days <= SOON_DAYS:
            links.append(f'<a href="{slug}.html" class="hot">{bp.esc(name)} odds</a>')
    return urls, "".join(links)


def write_page(bp, out_dir, slug, name, day, blurb, games, today, nxt):
    url = f"{bp.SITE_URL}{slug}.html"
    year = day.year
    nice = f"{day:%A} {day.day} {day:%B} {year}"
    rank = {k: n for n, k in enumerate(weekend.PRIORITY)}
    leagues = [lg["name"] for lg in sorted({lg["key"]: lg for lg, _ in games}.values(), key=lambda lg: rank.get(lg["key"], 99))]
    values = sorted(((lg, a, i) for lg, a in games for i in range(3) if bp.is_value(a, i) and len(a["books"]) >= 5),
                    key=lambda r: -r[1]["best"][r[2]]["edge"])[:10]
    past = day < today
    if past:
        status = (f'<section class="mp-card"><p style="margin:0">{bp.esc(name)} {year} has been played. '
                  + (f'Next up: <a href="{nxt[0]}.html">{bp.esc(nxt[1])} odds</a>, or ' if nxt else "")
                  + 'see <a href="best-bets.html">this weekend\'s best bets</a> and <a href="matches.html">every match with odds</a>.</p></section>')
    elif not games:
        status = (f'<section class="mp-card"><p style="margin:0">Bookmakers haven\'t priced the {bp.esc(name)} matches yet. '
                  'They usually do about a week before: this page fills in automatically as soon as they do.</p></section>')
    else:
        status = ""
    tables = []
    for lname in leagues:
        rows = [(lg, a) for lg, a in games if lg["name"] == lname]
        tables.append(f'<section class="mp-card"><h2>{bp.esc(lname)} on {bp.esc(name)}</h2>{weekend.big_table(bp, rows)}'
                      f'<p class="muted botw-small" style="margin:8px 0 0">Tap a match for every bookmaker\'s price and a button through to each one.</p></section>')
    count = len(games)
    lead = (f"{blurb} We compare {bp.esc(name)} odds from 20+ UK bookmakers and exchanges for all {count} matches "
            f"on {nice}, so you can see the best price for every result in one place.") if count else blurb
    faq = [
        (f"When are the {name} {year} football matches?",
         f"{name} {year} is {nice}. " + (f"We have odds for {count} matches in the {', '.join(leagues)}, kicking off from "
                                         f"{bp.uk_time(games[0][1]['kickoff']):%H:%M} UK time." if count else
                                         "Kick-off times appear here once bookmakers price the matches.")),
        (f"Where can I find the best {name} odds?",
         f"This page shows the best price from 20+ UK bookmakers and exchanges for every {name} match, updated daily "
         "and hourly on matchdays. Prices move quickly, so check the price on the bookmaker's site before you bet."),
        (f"What is a value bet on {name}?",
         "A value bet is a price that's higher than our estimate of the fair price, worked out from the betting "
         "exchanges and every bookmaker's odds. It doesn't mean the bet is likely to win, and any single bet can lose."),
    ]
    faq_ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
    body = f"""    <p class="crumbs"><a href="./">Home</a> › {bp.esc(name)} odds</p>
    {bp.crumbs_ld([("Home", bp.SITE_URL), (f"{name} odds", url)])}
    <script type="application/ld+json">{faq_ld}</script>
    <div class="mp-head"><div><h1>{bp.esc(name)} football odds {year}</h1>
      <div class="mp-meta">{nice} · {count} matches · best prices from 20+ UK bookmakers · updated hourly before kick-off</div></div>
      <div class="mp-actions"><button class="share-btn" data-share data-title="{bp.esc(name)} football odds {year}">Share</button></div></div>
    {status}
    {f'<section class="mp-card"><p style="margin:0">{lead}</p></section>' if count and not past else ''}
    {f'<section class="mp-card"><h2>{bp.esc(name)} value bets</h2>{weekend.value_table(bp, values)}<p class="muted botw-small" style="margin:8px 0 0">Value means the price is above our fair price, not that it will win. <a href="how-odds-work.html">How odds work</a>.</p></section>' if values and not past else ''}
    {''.join(tables) if not past else ''}
    <section class="mp-card"><h2>Bet of the Weekend</h2><p style="margin:0">Our pick of the best value price across the weekend's matches, with a public track record of every pick, win or lose: <a href="best-bets.html">see this weekend's best bets</a>.</p>{weekend.FOLLOW}</section>
    <section class="mp-card"><h2>{bp.esc(name)} odds: questions</h2>
      {''.join(f'<h3 style="margin:14px 0 4px;font-size:16px">{bp.esc(q)}</h3><p style="margin:0">{bp.esc(a)}</p>' for q, a in faq)}
    </section>
    <section class="mp-card"><p style="margin:0"><b>18+. Please gamble responsibly.</b> Holiday football is fun to bet on, but set a budget before the day and stick to it. Never chase losses. Free, confidential help 24/7: 0808 8020 133. <a href="responsible-gambling.html">More help and tools</a>.</p></section>"""
    title = f"{name} football odds {year}: best prices for every match | {bp.SITE_NAME}"
    desc = (f"{name} {year} football odds: the best price for all {count} matches ({', '.join(leagues)}) from 20+ UK bookmakers, plus value bets. Updated hourly."
            if count else f"{name} {year} football odds from 20+ UK bookmakers: best prices for every match, plus value bets.")
    og = games[0][1].get("og") if games else None
    (out_dir / f"{slug}.html").write_text(bp.page(title, desc, url, body, "./", og), encoding="utf-8")
