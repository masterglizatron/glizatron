"""Weekend best-bets page (best-bets.html) led by a single "Bet of the Weekend".

How the Bet of the Weekend is chosen (no opinions, only prices):
  * matches this weekend (Fri-Sun, UK time); if fewer than 3, the next 7 days
  * at least MIN_BOOKS bookmakers pricing the match, odds between MIN_ODDS and MAX_ODDS
  * the selection whose best price is furthest above our fair price (a "value" price),
    with fair prices from the betting exchanges trusted more than margin-removed averages
  * if nothing is value, we say so and show the price closest to our fair price
Built by build_pages.py; also returns a short card for the home page.
"""
from datetime import datetime, timedelta, UTC

MIN_BOOKS = 8
MIN_ODDS, MAX_ODDS = 1.40, 7.00
PRIORITY = ["soccer_epl", "soccer_uefa_champs_league", "soccer_spain_la_liga", "soccer_efl_champ",
            "soccer_italy_serie_a", "soccer_germany_bundesliga", "soccer_france_ligue_one"]


def window(bp):
    """(start, end, label) in UK wall-clock time for this or the coming weekend."""
    now = bp.uk_time(bp.NOW)
    wd = now.weekday()  # Mon 0 .. Sun 6
    fri = (now - timedelta(days=wd - 4)) if wd >= 4 else (now + timedelta(days=4 - wd))
    start = datetime(fri.year, fri.month, fri.day, tzinfo=UTC)
    return start, start + timedelta(days=3), "this weekend"


def sel_name(a, i):
    return "The draw" if i == 1 else f"{a['names'][i]} to win"


def bet_href(bp, book, i):
    aff = bp.AFFILIATE.get(book["key"])
    href = aff or (book.get("slips") or [""] * 3)[i] or book.get("page", "")
    return href, ("sponsored nofollow noopener" if aff else "nofollow noopener")


def bet_button(bp, book, i, text, cls="go"):
    href, rel = bet_href(bp, book, i)
    if not href:
        return ""
    return f'<a class="{cls}" href="{bp.esc(href)}" target="_blank" rel="{rel}">{bp.esc(text)}</a>'


def avg_price(a, i):
    return sum(b["prices"][i] for b in a["books"]) / len(a["books"])


def pick(bp, games):
    """Return (kind, league, a, i) for the Bet of the Weekend, or None."""
    best = None
    for league, a in games:
        if len(a["books"]) < MIN_BOOKS:
            continue
        for i in range(3):
            b = a["best"][i]
            if not (MIN_ODDS <= b["price"] <= MAX_ODDS):
                continue
            if bp.is_value(a, i):
                score = b["edge"] * (1.0 if a["fair_from_exchange"] else 0.85)
                if not best or best[0] != "value" or score > best[4]:
                    best = ("value", league, a, i, score)
            elif not best or best[0] == "gap":
                # No value anywhere (yet): the price closest to, or above, our fair price.
                if not best or b["edge"] > best[4]:
                    best = ("gap", league, a, i, b["edge"])
    return best[:4] if best else None


def hero(bp, kind, league, a, i, fetched):
    b = a["best"][i]
    f = b["books"][0]
    fair_price = 1 / b["fair"]
    chance = bp.pct(b["fair"], 0)
    src = "the betting exchanges' back and lay prices" if a["fair_from_exchange"] else "every bookmaker's price with its margin removed"
    if kind == "value":
        label = "Bet of the Weekend"
        why = (f"{bp.esc(bp.who(b))} {'is' if len(b['books']) == 1 else 'are'} offering <b>{b['price']:.2f}</b>, "
               f"which is <b>{bp.pct(b['edge'])} above our fair price</b> of {fair_price:.2f}. We work out the fair price from {src}, "
               f"across {len(a['books'])} bookmakers and exchanges. That's the biggest edge of any selection this weekend "
               f"between odds of {MIN_ODDS:.2f} and {MAX_ODDS:.2f}.")
    else:
        label = "Best price of the weekend"
        why = (f"No price this weekend is far enough above our fair price to count as value, so this is the closest: "
               f"{bp.esc(bp.who(b))} {'has' if len(b['books']) == 1 else 'have'} <b>{b['price']:.2f}</b> against our fair price of "
               f"{fair_price:.2f} and an average of {avg_price(a, i):.2f} across {len(a['books'])} bookmakers. A value pick will appear here "
               f"as soon as one turns up.")
    reality = (f"It's still a bet, not a sure thing. The market gives this about {a_chance(bp, b['fair'])} chance, so it loses more often than "
               f"some people expect. Only stake what you're happy to lose." if b["fair"] < 0.5 else
               f"It's still a bet, not a sure thing: the market gives this about {a_chance(bp, b['fair'])} chance, so it will lose sometimes. "
               f"Only stake what you're happy to lose.")
    return f"""<section class="botw" style="--lc:{bp.esc(league['color'])}">
      <div class="botw-label">{label}</div>
      <h2 class="botw-sel">{bp.esc(sel_name(a, i))}</h2>
      <p class="botw-match"><a href="match/{a['slug']}.html">{bp.esc(a['names'][0])} v {bp.esc(a['names'][2])}</a> · {bp.esc(league['name'])} · <time datetime="{bp.esc(a['ev']['commence_time'])}">{bp.when(a['kickoff'])}</time> UK time</p>
      <div class="botw-nums">
        <div><small>Best price</small><b>{b['price']:.2f}</b><span>{bp.frac(b['price'])} · {bp.esc(f['title'])}</span></div>
        <div><small>Fair price</small><b>{fair_price:.2f}</b><span>{chance} chance</span></div>
        <div><small>{'Edge' if kind == 'value' else 'Vs fair price'}</small><b>{'+' if b['edge'] >= 0 else ''}{bp.pct(b['edge'])}</b><span>{len(a['books'])} bookmakers compared</span></div>
      </div>
      <div class="botw-go">{bet_button(bp, f, i, f"Bet at {f['title']}")}<a class="share-btn" href="match/{a['slug']}.html">Compare every bookmaker</a></div>
      <p>{why}</p>
      <p class="botw-real">{reality}</p>
      <p class="muted botw-small">Odds checked {bp.when(fetched)} UK time and change quickly: check the price on {bp.esc(f['title'])}'s site before you bet. 18+.</p>
    </section>"""


def a_chance(bp, p):
    return bp.a_an(bp.pct(p, 0))


def value_table(bp, rows):
    trs = []
    for league, a, i in rows:
        b = a["best"][i]
        f = b["books"][0]
        trs.append(f'<tr><td><b>{bp.esc(sel_name(a, i))}</b><small><a href="match/{a["slug"]}.html">{bp.esc(a["names"][0])} v {bp.esc(a["names"][2])}</a> · {bp.esc(league["name"])}</small></td>'
                   f'<td class="nowrap">{bp.when(a["kickoff"])}</td><td><b>{b["price"]:.2f}</b><small>{bp.esc(f["title"])}</small></td>'
                   f'<td>{1 / b["fair"]:.2f}<small>{bp.pct(b["fair"], 0)} chance</small></td><td><span class="vbadge">+{bp.pct(b["edge"])}</span></td>'
                   f'<td>{bet_button(bp, f, i, "Bet", "go sm")}</td></tr>')
    return f"""<table class="books league-table">
        <thead><tr><th>Selection</th><th>Kick-off (UK)</th><th>Best price</th><th>Fair price</th><th>Edge</th><th></th></tr></thead>
        <tbody>{''.join(trs)}</tbody></table>"""


def big_table(bp, games):
    trs = []
    for league, a in games:
        cells = "".join(f'<td><b>{b["price"]:.2f}</b><small>{bp.esc(b["books"][0]["title"])}</small></td>' for b in a["best"])
        trs.append(f'<tr><td class="lt-when">{bp.when(a["kickoff"])}</td><td class="lt-match"><a href="match/{a["slug"]}.html">'
                   f'{bp.esc(a["names"][0])} v {bp.esc(a["names"][2])}</a><small>{bp.esc(league["name"])}</small></td>{cells}</tr>')
    return f"""<table class="books league-table">
        <thead><tr><th>Kick-off (UK)</th><th>Match</th><th>Home</th><th>Draw</th><th>Away</th></tr></thead>
        <tbody>{''.join(trs)}</tbody></table>"""


def build(bp, out_dir, by_league, fetched):
    """Write best-bets.html. Returns (sitemap url, home-page card HTML)."""
    start, end, label = window(bp)
    games = [(lg, a) for lg, items in by_league for a in items if start <= bp.uk_time(a["kickoff"]) < end]
    if len(games) < 3:
        start, end, label = bp.uk_time(bp.NOW), bp.uk_time(bp.NOW) + timedelta(days=7), "the next 7 days"
        games = [(lg, a) for lg, items in by_league for a in items if a["kickoff"] <= bp.NOW + timedelta(days=7)]
    rank = {k: n for n, k in enumerate(PRIORITY)}
    big = sorted(games, key=lambda g: (rank.get(g[0]["key"], 99), -len(g[1]["books"]), g[1]["kickoff"]))[:10]
    big.sort(key=lambda g: g[1]["kickoff"])
    values = sorted(((lg, a, i) for lg, a in games for i in range(3) if bp.is_value(a, i) and len(a["books"]) >= 5),
                    key=lambda r: -r[1]["best"][r[2]]["edge"])
    choice = pick(bp, games)
    if label == "this weekend":
        last = end - timedelta(days=1)
        dates = f"{start:%a} {start.day} {start:%b} to {last:%a} {last.day} {last:%b}"
    else:
        dates = "the next 7 days"
    title_when = "this weekend" if label == "this weekend" else "the next 7 days"
    url = f"{bp.SITE_URL}best-bets.html"
    if choice:
        kind, lg, a, i = choice
        top = hero(bp, kind, lg, a, i, fetched)
        b = a["best"][i]
        desc = (f"Bet of the Weekend: {sel_name(a, i)} at {b['price']:.2f} ({a['names'][0]} v {a['names'][2]}). "
                f"Plus every value price and the best odds for the biggest matches {title_when}, from 20+ UK bookmakers.")
    else:
        top = f'<section class="mp-card"><p style="margin:0">No matches have odds for {title_when} yet. Bookmakers usually price weekend matches by Tuesday: check back then.</p></section>'
        desc = f"The best bets and best odds {title_when} from 20+ UK bookmakers, updated hourly before kick-off."
    others = [r for r in values if not (choice and r[1] is choice[2] and r[2] == choice[3])][:10]
    body = f"""    <p class="crumbs"><a href="./">Home</a> › Best bets</p>
    {bp.crumbs_ld([("Home", bp.SITE_URL), ("Best bets", url)])}
    <div class="mp-head"><div><h1>Best bets {title_when}</h1>
      <div class="mp-meta">{dates.capitalize() if dates[0].islower() else dates} · picked by the numbers from {max((len(a['books']) for _, a in games), default=0)} UK bookmakers and exchanges · updated hourly before kick-off</div></div>
      <div class="mp-actions"><button class="share-btn" data-share data-title="Best bets {title_when}">Share</button></div></div>
    {top}
    <section class="mp-card"><h2>More value bets {title_when}</h2>
      {value_table(bp, others) if others else '<p style="margin:0">No other prices are far enough above our fair price to count as value right now. They come and go as bookmakers move their odds.</p>'}
    </section>
    {f'<section class="mp-card"><h2>Best odds for the biggest matches</h2>{big_table(bp, big)}</section>' if big else ''}
    <section class="mp-card"><h2>How we pick</h2>
      <p>We don't pick winners. We look for prices that are too high. For every match we work out a fair price, from the betting exchanges where their market is busy, otherwise from every bookmaker's odds with their margins removed. A price at least {bp.pct(bp.THRESHOLD, 0)} above fair counts as value.</p>
      <p style="margin:0">The Bet of the Weekend is the value price with the biggest edge, from a match at least {MIN_BOOKS} bookmakers are pricing, at odds between {MIN_ODDS:.2f} and {MAX_ODDS:.2f} so it isn't a long shot. It can change during the weekend as prices move. Over many bets, value prices should do better than average prices, but any single bet can lose. <a href="how-odds-work.html">How odds work</a>.</p>
    </section>
    <section class="mp-card offers-sec" data-offers-wrap hidden><h2>Sign-up offers</h2><div class="offers-grid" data-offers="3"></div><p style="margin:10px 0 0"><a href="offers.html">See all offers</a></p></section>
    <section class="mp-card"><p style="margin:0"><b>18+. Please gamble responsibly.</b> These are estimates from prices, not tips or promises. Set a budget, never chase losses, and remember betting isn't a way to make money. Free, confidential help 24/7: 0808 8020 133. <a href="responsible-gambling.html">More help and tools</a>.</p></section>"""
    title = (f"Best bets {title_when}: Bet of the Weekend and value odds | {bp.SITE_NAME}")
    (out_dir / "best-bets.html").write_text(bp.page(title, desc, url, body, "./", choice and choice[2].get("og")), encoding="utf-8")

    card = ""
    if choice:
        kind, lg, a, i = choice
        b = a["best"][i]
        tag = f'+{bp.pct(b["edge"])} value' if kind == "value" else "closest to fair price"
        card = (f'<a class="botw-card" href="best-bets.html" style="--lc:{bp.esc(lg["color"])}">'
                f'<span class="botw-label">{"Bet of the Weekend" if kind == "value" else "Best price of the weekend"}</span>'
                f'<span class="botw-line"><b>{bp.esc(sel_name(a, i))}</b> at <b class="g">{b["price"]:.2f}</b> with {bp.esc(b["books"][0]["title"])}</span>'
                f'<span class="botw-sub">{bp.esc(a["names"][0])} v {bp.esc(a["names"][2])} · {bp.when(a["kickoff"])} · {tag}</span>'
                f'<span class="botw-more">See all the best bets →</span></a>')
    return url, card
