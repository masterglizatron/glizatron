"""Team odds pages (team/<slug>.html) and a team index (team/index.html).

Match pages disappear after kick-off; team pages stay at the same address, so they can
build up search rankings for searches like "Arsenal odds". Every team we have ever seen
is remembered in data/teams.json, so a team page keeps working (with a "no fixtures
right now" message) during breaks instead of vanishing. Built by build_pages.py.
"""
import json

UCL = "soccer_uefa_champs_league"


def team_slug(bp, name):
    return bp.slug(name)


def load_registry(bp):
    path = bp.HERE / "data" / "teams.json"
    try:
        return json.loads(path.read_text(encoding="utf-8")), path
    except Exception:
        return {}, path


def row(bp, a, league, team):
    side = 0 if a["names"][0] == team else 2
    cells = []
    for i, b in enumerate(a["best"]):
        badge = f' <span class="vbadge">+{bp.pct(b["edge"], 0)}</span>' if bp.is_value(a, i) else ""
        cells.append(f'<td><b>{b["price"]:.2f}</b>{badge}<small>{bp.esc(b["books"][0]["title"])}</small></td>')
    venue = "H" if side == 0 else "A"
    return (f'<tr><td class="lt-when">{bp.when(a["kickoff"])}</td>'
            f'<td class="lt-match"><a href="../match/{a["slug"]}.html">{bp.esc(a["names"][0])} v {bp.esc(a["names"][2])}</a>'
            f'<small>{bp.esc(league["name"])} · {venue}</small></td>{"".join(cells)}</tr>')


def team_page(bp, name, info, games, fetched):
    url = f"{bp.SITE_URL}team/{info['slug']}.html"
    league_name, league_slug = info["league"], info["league_slug"]
    if games:
        league, a = games[0]
        side = 0 if a["names"][0] == name else 2
        opp = a["names"][2 - side]
        b = a["best"][side]
        fair = b["fair"]
        lead = (f"{bp.esc(name)} play {bp.esc(opp)} {'at home' if side == 0 else 'away'} in the {bp.esc(league['name'])} "
                f"on {bp.when(a['kickoff'])} UK time. The best price for {bp.esc(name)} to win is <b>{b['price']:.2f}</b> "
                f"({bp.frac(b['price'])}) with {bp.esc(bp.who(b))}. With bookmakers' margins removed, the market gives them "
                f"{bp.a_an(bp.pct(fair, 0))} chance of winning.")
        if len(games) > 1:
            lead += f" Below are the best prices for their next {len(games)} matches."
        table = f"""<section class="mp-card">
        <table class="books league-table">
          <thead><tr><th>Kick-off (UK)</th><th>Match</th><th>Home</th><th>Draw</th><th>Away</th></tr></thead>
          <tbody>{''.join(row(bp, a, lg, name) for lg, a in games)}</tbody>
        </table>
        <p class="muted" style="margin-top:10px">Best decimal odds and the bookmaker offering them (H = home, A = away). Odds checked {bp.when(fetched)} UK time; always check the price with the bookmaker before you bet.</p>
      </section>"""
        desc = (f"Compare {name} odds from UK bookmakers. Next match: {a['names'][0]} v {a['names'][2]}, "
                f"{bp.when(a['kickoff'], True)}. Best price for {name} to win: {b['price']:.2f}. Updated daily and before kick-off.")
        k = bp.uk_time(a["kickoff"])
        desc = (f"{name} next match: {a['names'][0]} vs {a['names'][2]}, {k:%a} {k.day} {k:%b} at {k:%H:%M} UK time. "
                f"Best odds for {name} to win: {b['price']:.2f}, compared across 15+ UK bookmakers. Updated hourly before kick-off.")
        faq = [
            (f"When is {name}'s next match?",
             f"{name}'s next match is {a['names'][0]} vs {a['names'][2]} in the {league['name']}, kicking off at "
             f"{k:%H:%M} UK time on {k:%A} {k.day} {k:%B} {k.year}."),
            (f"What are {name}'s next match odds?",
             f"{name} play {opp} {'at home' if side == 0 else 'away'} in the {league['name']} on {bp.when(a['kickoff'], True)} UK time. "
             f"The best UK price for {name} to win is currently {b['price']:.2f} ({bp.frac(b['price'])}) with {bp.who(b)}."),
            (f"What chance do bookmakers give {name} to win?",
             f"Once bookmakers' profit margins are removed, the market gives {name} roughly {bp.a_an(bp.pct(fair, 0))} chance of winning their next match. Prices move quickly as team news breaks."),
            (f"How can I get the best odds on {name}?",
             f"Compare all 15+ UK bookmakers and commission-adjusted exchanges on this page before betting, or check our live UK bookmaker margins table to see which bookmakers currently pay out the most."),
        ]
    else:
        lead = (f"There are no {bp.esc(name)} matches with odds right now. Bookmakers usually price matches a week or two "
                f"ahead, and they appear here as soon as they do.")
        table = ""
        desc = f"Compare {name} odds from UK bookmakers on every upcoming match. Updated daily."
        faq = [
            (f"When do {name} match odds appear here?",
             f"UK bookmakers normally open match-result odds one to two weeks before kick-off. This page fills in automatically as soon as {name}'s next {league_name} fixture is priced."),
            (f"How often are {name} odds updated?",
             f"Odds refresh daily and every hour in the three hours before kick-off, when line-ups and team news move prices most."),
        ]
    faq_ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in faq
    ]}, ensure_ascii=False).replace("</", "<\\/")
    follow = ('<p class="follow-x">Get the Bet of the Weekend every Friday and the result every Monday: follow '
              '<a href="https://x.com/Pitchsideodds" target="_blank" rel="noopener me"><b>@Pitchsideodds</b> on X</a> or join us '
              '<a href="https://t.me/pitchsideodds" target="_blank" rel="noopener me">on <b>Telegram</b></a>.</p>')
    body = f"""    <p class="crumbs"><a href="../">Home</a> › <a href="../league/{league_slug}.html">{bp.esc(league_name)}</a> › <a href="./">Teams</a> › {bp.esc(name)}</p>
    {bp.crumbs_ld([("Home", bp.SITE_URL), (league_name, f"{bp.SITE_URL}league/{league_slug}.html"), ("Teams", f"{bp.SITE_URL}team/"), (name, url)])}
    <script type="application/ld+json">{faq_ld}</script>
    <div style="--lc:{bp.esc(info['color'])}">
      <div class="mp-head"><div><span class="mp-lg">{bp.esc(league_name)}</span><h1>{bp.esc(name)} odds</h1>
        <div class="mp-meta">{lead}</div></div></div>
      {table}
      <section class="mp-card"><h2>{bp.esc(name)} odds: questions</h2>
        {''.join(f'<h3 style="margin:12px 0 4px;font-size:15.5px">{bp.esc(q)}</h3><p style="margin:0">{bp.esc(ans)}</p>' for q, ans in faq)}
      </section>
      <section class="mp-card"><p style="margin:0">More: <a href="../league/{league_slug}.html">all {bp.esc(league_name)} odds</a> · <a href="../best-bets.html">best bets</a> · <a href="../bookmaker-margins.html">UK bookmaker margins</a> · <a href="../calculators/acca-calculator.html">acca calculator</a> · <a href="./">every team</a></p>{follow}<section class="nl-box" data-newsletter></section></section>
      <section class="mp-card offers-sec" data-offers-wrap hidden><h2>Sign-up offers</h2><p class="muted" style="margin:0 0 10px">New-customer offers from bookmakers we work with. Check the full terms before you sign up.</p><div class="offers-grid" data-offers="3"></div><p style="margin:10px 0 0"><a href="../offers.html">See all offers</a></p></section>
      <section class="mp-card"><p style="margin:0"><b>18+. Please gamble responsibly.</b> Odds show what bookmakers think, not what will happen. Free, confidential help is available 24/7 on 0808 8020 133. <a href="../responsible-gambling.html">More help and tools</a>.</p></section>
    </div>"""
    return bp.page(f"{name} next match: fixtures, kick-off time and odds | {bp.SITE_NAME}", desc, url, body, "../")


def index_page(bp, registry, upcoming):
    groups = {}
    for name, info in registry.items():
        groups.setdefault(info["league"], []).append((name, info))
    order = [l["name"] for l in bp.LEAGUES]
    blocks = []
    for league_name in sorted(groups, key=lambda n: order.index(n) if n in order else 99):
        teams = sorted(groups[league_name])
        color = teams[0][1]["color"]
        lis = "".join(f'<li><a href="{i["slug"]}.html"><span>{bp.esc(n)} odds</span>'
                      f'<small>{"next match priced" if n in upcoming else "no fixtures priced"}</small></a></li>'
                      for n, i in teams)
        blocks.append(f'<section class="mp-card lg-block" style="--lc:{bp.esc(color)}"><h2>{bp.esc(league_name)}</h2><ul class="mp-list">{lis}</ul></section>')
    body = f"""    <p class="crumbs"><a href="../">Home</a> › Teams</p>
    {bp.crumbs_ld([("Home", bp.SITE_URL), ("Teams", f"{bp.SITE_URL}team/")])}
    <div class="mp-head"><div><h1>Football odds by team</h1>
      <div class="mp-meta">Choose a team to see the best price for their next matches from every UK bookmaker.</div></div></div>
    {''.join(blocks)}"""
    return bp.page(f"Football odds by team | {bp.SITE_NAME}",
                   "Find the best odds for your team's next matches: every club in the Premier League, Championship, La Liga, "
                   "Serie A, Bundesliga, Ligue 1 and the Champions League.", f"{bp.SITE_URL}team/", body, "../")


def build(bp, out_dir, by_league, fetched):
    """Write team pages; returns sitemap entries [(url, lastmod or None)]."""
    registry, reg_path = load_registry(bp)
    games = {}
    for league, items in by_league:
        for a in items:
            for name in (a["names"][0], a["names"][2]):
                games.setdefault(name, []).append((league, a))
                info = registry.get(name)
                # Home league: the first domestic league we see the team in (the Champions League only if nothing else).
                if info is None or (info["league_key"] == UCL and league["key"] != UCL):
                    registry[name] = dict(slug=team_slug(bp, name), league=league["name"], league_key=league["key"],
                                          league_slug=bp.league_slug(league), color=league["color"])
    tdir = out_dir / "team"
    tdir.mkdir(parents=True, exist_ok=True)
    for old in tdir.glob("*.html"):
        old.unlink()
    today = fetched.date().isoformat()
    urls = [(f"{bp.SITE_URL}team/", today)]
    for name, info in registry.items():
        mine = sorted(games.get(name, []), key=lambda g: g[1]["kickoff"])
        (tdir / f"{info['slug']}.html").write_text(team_page(bp, name, info, mine, fetched), encoding="utf-8")
        urls.append((f"{bp.SITE_URL}team/{info['slug']}.html", today if mine else None))
    (tdir / "index.html").write_text(index_page(bp, registry, set(games)), encoding="utf-8")
    try:  # remember every team, so its page survives breaks between fixtures
        reg_path.parent.mkdir(parents=True, exist_ok=True)
        reg_path.write_text(json.dumps(dict(sorted(registry.items())), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    except Exception as e:
        print("team list not saved:", e)
    return urls
