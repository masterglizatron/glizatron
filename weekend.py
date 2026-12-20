"""Weekend best-bets page (best-bets.html) led by a single "Bet of the Weekend".

How the Bet of the Weekend is chosen (no opinions, only prices):
  * matches this weekend (Fri-Sun, UK time); if fewer than 3, the next 7 days
  * at least MIN_BOOKS bookmakers pricing the match, odds between MIN_ODDS and MAX_ODDS
  * the selection whose best price is furthest above our fair price (a "value" price),
    with fair prices from the betting exchanges trusted more than margin-removed averages
  * if nothing is value, we say so and show the price closest to our fair price
Track record: the pick is locked with the first odds update of the weekend (usually Friday
8am) and saved to data/picks.json at that price. fetch_odds.py settles it from the scores feed
after the match. Every locked pick stays in the record, won or lost.
Built by build_pages.py; also returns a short card for the home page.
"""
import json
from datetime import datetime, timedelta, UTC

STAKE = 10  # the record shows profit or loss at this stake per pick
X_URL = "https://x.com/Pitchsideodds"
TG_URL = "https://t.me/pitchsideodds"
FOLLOW = (f'<p class="follow-x">Get the Bet of the Weekend every Friday and the result every Monday: follow '
          f'<a href="{X_URL}" target="_blank" rel="noopener me"><b>@Pitchsideodds</b> on X</a> or join us '
          f'<a href="{TG_URL}" target="_blank" rel="noopener me">on <b>Telegram</b></a>.</p>'
          '<section class="nl-box" data-newsletter></section>')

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


def load_picks(path):
    try:
        return json.loads(path.read_text(encoding="utf-8")).get("picks", [])
    except Exception:
        return []


def lock(bp, choice, wkey):
    kind, lg, a, i = choice
    b = a["best"][i]
    return {"weekend": wkey, "locked": bp.NOW.isoformat(timespec="minutes"), "kind": kind,
            "event_id": a["ev"]["id"], "sport": lg["key"], "league": lg["name"], "color": lg["color"],
            "home": a["ev"]["home_team"], "away": a["ev"]["away_team"], "kickoff": a["ev"]["commence_time"],
            "sel": i, "selection": sel_name(a, i), "price": round(b["price"], 2), "book": b["books"][0]["title"],
            "fair": round(b["fair"], 4), "edge": round(b["edge"], 4), "books": len(a["books"]), "result": None}


def profit(p):
    return {"won": STAKE * (p["price"] - 1), "lost": -STAKE}.get(p.get("result"), 0.0)


def money(x):
    return ("+" if x > 0 else "-" if x < 0 else "") + f"£{abs(x):.2f}"


def status(bp, p):
    r = p.get("result")
    if r == "won":
        return f'<span class="rec-won">Won</span> {bp.esc(p.get("score", ""))}'
    if r == "lost":
        return f'<span class="rec-lost">Lost</span> {bp.esc(p.get("score", ""))}'
    if r == "void":
        return '<span class="rec-void">Void</span> stake back'
    return '<span class="rec-void">Waiting for the result</span>'


def locked_card(bp, p):
    """The Bet of the Weekend after its match has kicked off."""
    ko = bp.parse_time(p["kickoff"])
    done = p.get("result")
    return f"""<section class="botw" style="--lc:{bp.esc(p['color'])}">
      <div class="botw-label">Bet of the Weekend</div>
      <h2 class="botw-sel">{bp.esc(p['selection'])}</h2>
      <p class="botw-match"><b>{bp.esc(p['home'])} v {bp.esc(p['away'])}</b> · {bp.esc(p['league'])} · {bp.when(ko)} UK time</p>
      <div class="botw-nums">
        <div><small>Locked price</small><b>{p['price']:.2f}</b><span>{bp.frac(p['price'])} · {bp.esc(p['book'])}</span></div>
        <div><small>Fair price</small><b>{1 / p['fair']:.2f}</b><span>{bp.pct(p['fair'], 0)} chance</span></div>
        <div><small>Result</small><b class="rec-big">{status(bp, p)}</b><span>{money(profit(p)) + f' at £{STAKE}' if done else 'Kicked off'}</span></div>
      </div>
      <p class="muted botw-small" style="margin:0">The match has kicked off, so this pick can no longer be backed. See how every pick has done in <a href="#record">our track record</a>.</p>
    </section>"""


def record_section(bp, picks):
    done = [p for p in picks if p.get("result") in ("won", "lost", "void")]
    won = sum(p["result"] == "won" for p in done)
    lost = sum(p["result"] == "lost" for p in done)
    staked = STAKE * (won + lost)
    total = sum(profit(p) for p in done)
    rows = []
    for p in sorted(picks, key=lambda p: p["kickoff"], reverse=True):
        ko = bp.parse_time(p["kickoff"])
        tag = "" if p["kind"] == "value" else "<small>closest to fair price: no value that weekend</small>"
        rows.append(f'<tr><td class="nowrap">{ko.day} {ko:%b %Y}</td><td><b>{bp.esc(p["selection"])}</b>{tag}'
                    f'<small>{bp.esc(p["home"])} v {bp.esc(p["away"])} · {bp.esc(p["league"])}</small></td>'
                    f'<td><b>{p["price"]:.2f}</b><small>{bp.esc(p["book"])}</small></td><td>{status(bp, p)}</td>'
                    f'<td class="nowrap">{money(profit(p)) if p.get("result") else "–"}</td></tr>')
    if done:
        cls = "rec-won" if total >= 0 else "rec-lost"
        summary = (f'<div class="rec-sum"><div><small>Settled</small><b>{len(done)}</b></div><div><small>Won</small><b>{won}</b></div>'
                   f'<div><small>Lost</small><b>{lost}</b></div><div><small>Profit at £{STAKE} a pick</small><b class="{cls}">{money(total)}</b></div>'
                   f'<div><small>Return on stakes</small><b>{(total / staked * 100 if staked else 0):+.0f}%</b></div></div>')
    else:
        summary = "<p>The first result will appear here after the match. Every pick stays in this record, won or lost.</p>"
    table = (f'<table class="books league-table rec-table"><thead><tr><th>Date</th><th>Pick</th><th>Locked price</th>'
             f'<th>Result</th><th>£{STAKE} stake</th></tr></thead><tbody>{"".join(rows)}</tbody></table>') if rows else ""
    return f"""<section class="mp-card" id="record"><h2>Bet of the Weekend track record</h2>
      {summary}{table}
      <p class="muted botw-small" style="margin:10px 0 0">Each pick is locked with the first odds update of the weekend (usually Friday morning) at the best price available then, and recorded at that price. Results are added automatically after the match. A handful of results says very little: luck dominates for hundreds of bets, and past results don't mean future ones.</p>
    </section>"""


def hero(bp, kind, league, a, i, fetched, locked=None, provisional=False):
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
    lock_note = ""
    if locked:
        moved = abs(locked["price"] - b["price"]) >= 0.005
        since = " Prices have moved since; the numbers above are the latest." if moved else ""
        lock_note = (f'<p class="muted">Locked {bp.when(bp.parse_time(locked["locked"]))} at <b>{locked["price"]:.2f}</b> '
                     f'with {bp.esc(locked["book"])}: that&rsquo;s the price our <a href="#record">track record</a> uses.{since}</p>')
    elif provisional:
        lock_note = '<p class="muted">Not locked yet: this can change as prices move. We lock the Bet of the Weekend with the first odds update on Friday morning and record it in our <a href="#record">track record</a>.</p>'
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
      {lock_note}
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


def acca_comparison(bp, games):
    """Compare UK bookmakers on an objective 4-fold of the weekend's four shortest-priced favourites."""
    cands = []
    for lg, a in games:
        if len(a["books"]) < MIN_BOOKS:
            continue
        best_side = max((0, 2), key=lambda i: a["best"][i]["fair"])
        b = a["best"][best_side]
        if 1.25 <= b["price"] <= 2.40:
            cands.append((b["fair"], lg, a, best_side))
    cands.sort(key=lambda x: -x[0])
    legs = cands[:4]
    if len(legs) < 4:
        return ""
    # Compare traditional UK bookmakers (exchanges do not offer multi-leg accumulators)
    common = set(b["key"] for b in legs[0][2]["books"] if not b["commission"])
    for _, _, a, _ in legs[1:]:
        common &= {b["key"] for b in a["books"] if not b["commission"]}
    if len(common) < 2:
        return ""
    combos = []
    for key in common:
        comb = 1.0
        title = key
        for _, _, a, i in legs:
            bk = next(b for b in a["books"] if b["key"] == key)
            comb *= bk["prices"][i]
            title = bk["title"]
        combos.append((comb, key, title))
    combos.sort(key=lambda x: -x[0])
    best_p, best_key, best_title = combos[0]
    worst_p, worst_key, worst_title = combos[-1]
    stake = STAKE
    diff = stake * (best_p - worst_p)
    fair_prob = 1.0
    for fp, _, _, _ in legs:
        fair_prob *= fp
    leg_lis = "".join(
        f'<li><a href="match/{a["slug"]}.html"><b>{bp.esc(sel_name(a, i))}</b></a> '
        f'<span class="muted">({bp.esc(a["names"][0])} v {bp.esc(a["names"][2])}, {bp.when(a["kickoff"])})</span></li>'
        for _, _, a, i in legs
    )
    shown = combos[:5] + ([combos[-1]] if len(combos) > 5 else [])
    rows = []
    for idx, (p, key, title) in enumerate(shown):
        cls = ' class="top"' if idx == 0 else ""
        label = f'<a href="bookmakers/{bp.slug(title)}.html"><b>{bp.esc(title)}</b></a>'
        tag = ' <small class="muted">(lowest)</small>' if idx == len(shown) - 1 and len(combos) > 5 else ""
        rows.append(
            f'<tr><td>{label}{tag}</td><td{cls}><b>{p:.2f}</b> <small class="muted">({bp.frac(p)})</small></td>'
            f'<td{cls}>£{stake * p:.2f}</td></tr>'
        )
    return f"""<section class="mp-card" id="acca-compare">
      <h2>Example 4-fold acca: how much bookmakers differ</h2>
      <p style="margin:0 0 10px">Small odds gaps multiply in an accumulator. Taking the four shortest-priced favourites {('this weekend' if len(games) >= 4 else '')} as a purely mathematical example (combined fair chance about <b>{bp.pct(fair_prob, 1)}</b> — not a tip):</p>
      <ul style="margin:0 0 12px;padding-left:20px">{leg_lis}</ul>
      <p style="margin:0 0 10px">On a <b>£{stake} stake</b>, <b>{bp.esc(best_title)}</b> returns <b>£{stake * best_p:.2f}</b> ({best_p:.2f}) compared with <b>£{stake * worst_p:.2f}</b> ({worst_p:.2f}) at {bp.esc(worst_title)} — a <b>£{diff:.2f} gap</b> across {len(combos)} UK bookmakers on the exact same four teams.</p>
      <div style="overflow-x:auto">
        <table class="books">
          <thead><tr><th>Bookmaker</th><th>4-fold odds</th><th>£{stake} returns</th></tr></thead>
          <tbody>{''.join(rows)}</tbody>
        </table>
      </div>
      <p class="muted botw-small" style="margin:10px 0 0">Exchanges excluded (they don't take traditional accas). Build your own accumulator in the <a href="./">live bet slip</a> or check returns with our <a href="calculators/acca-calculator.html">free accumulator calculator</a>.</p>
    </section>"""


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

    # Lock this weekend's pick once the weekend has started, and keep it for the record.
    picks_path = bp.HERE / "data" / "picks.json"
    picks = load_picks(picks_path)
    wkey = start.date().isoformat() if label == "this weekend" else None
    locked = next((p for p in picks if p["weekend"] == wkey), None) if wkey else None
    if wkey and not locked and choice and bp.uk_time(bp.NOW) >= start:
        locked = lock(bp, choice, wkey)
        picks.append(locked)
        picks_path.parent.mkdir(exist_ok=True)
        picks_path.write_text(json.dumps({"picks": picks}, indent=1) + "\n", encoding="utf-8")
        print(f"Locked Bet of the Weekend: {locked['selection']} at {locked['price']}")
    if locked:
        live = next(((lg, a) for lg, a in games if a["ev"]["id"] == locked["event_id"]), None)
        choice = (locked["kind"], live[0], live[1], locked["sel"]) if live else None
    if locked and not choice:
        top = locked_card(bp, locked)
        desc = (f"Bet of the Weekend: {locked['selection']} at {locked['price']:.2f} ({locked['home']} v {locked['away']}). "
                f"Plus every value price {title_when} and our full track record.")
    elif choice:
        kind, lg, a, i = choice
        top = hero(bp, kind, lg, a, i, fetched, locked, provisional=label == "this weekend" and not locked)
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
    {FOLLOW}
    <section class="mp-card"><h2>More value bets {title_when}</h2>
      {value_table(bp, others) if others else '<p style="margin:0">No other prices are far enough above our fair price to count as value right now. They come and go as bookmakers move their odds.</p>'}
    </section>
    {f'<section class="mp-card"><h2>Best odds for the biggest matches</h2>{big_table(bp, big)}</section>' if big else ''}
    {acca_comparison(bp, games)}
    {record_section(bp, picks)}
    <section class="mp-card"><h2>How we pick</h2>
      <p>We don't pick winners. We look for prices that are too high. For every match we work out a fair price, from the betting exchanges where their market is busy, otherwise from every bookmaker's odds with their margins removed. A price at least {bp.pct(bp.THRESHOLD, 0)} above fair counts as value.</p>
      <p style="margin:0">The Bet of the Weekend is the value price with the biggest edge, from a match at least {MIN_BOOKS} bookmakers are pricing, at odds between {MIN_ODDS:.2f} and {MAX_ODDS:.2f} so it isn't a long shot. It's locked with the first odds update of the weekend and recorded at that price, win or lose. Over many bets, value prices should do better than average prices, but any single bet can lose. <a href="how-odds-work.html">How odds work</a>.</p>
    </section>
    <section class="mp-card offers-sec" data-offers-wrap hidden><h2>Sign-up offers</h2><div class="offers-grid" data-offers="3"></div><p style="margin:10px 0 0"><a href="offers.html">See all offers</a></p></section>
    <section class="mp-card"><p style="margin:0"><b>18+. Please gamble responsibly.</b> These are estimates from prices, not tips or promises. Set a budget, never chase losses, and remember betting isn't a way to make money. Free, confidential help 24/7: 0808 8020 133. <a href="responsible-gambling.html">More help and tools</a>.</p></section>"""
    title = (f"Best bets {title_when}: Bet of the Weekend and value odds | {bp.SITE_NAME}")
    (out_dir / "best-bets.html").write_text(bp.page(title, desc, url, body, "./", choice and choice[2].get("og")), encoding="utf-8")

    card = ""
    if locked and not choice:
        card = (f'<a class="botw-card" href="best-bets.html" style="--lc:{bp.esc(locked["color"])}">'
                f'<span class="botw-label">Bet of the Weekend</span>'
                f'<span class="botw-line"><b>{bp.esc(locked["selection"])}</b> at <b class="g">{locked["price"]:.2f}</b>: {status(bp, locked)}</span>'
                f'<span class="botw-sub">{bp.esc(locked["home"])} v {bp.esc(locked["away"])} · {bp.esc(locked["league"])}</span>'
                f'<span class="botw-more">See the track record →</span></a>')
    elif choice:
        kind, lg, a, i = choice
        b = a["best"][i]
        tag = f'+{bp.pct(b["edge"])} value' if kind == "value" else "closest to fair price"
        card = (f'<a class="botw-card" href="best-bets.html" style="--lc:{bp.esc(lg["color"])}">'
                f'<span class="botw-label">{"Bet of the Weekend" if kind == "value" else "Best price of the weekend"}</span>'
                f'<span class="botw-line"><b>{bp.esc(sel_name(a, i))}</b> at <b class="g">{b["price"]:.2f}</b> with {bp.esc(b["books"][0]["title"])}</span>'
                f'<span class="botw-sub">{bp.esc(a["names"][0])} v {bp.esc(a["names"][2])} · {bp.when(a["kickoff"])} · {tag}</span>'
                f'<span class="botw-more">See all the best bets →</span></a>')
    return url, card
