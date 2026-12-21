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

TOURNAMENTS = [  # Permanent annual UK football tournament hubs published months ahead for search
    dict(
        slug="fa-cup-odds",
        name="FA Cup",
        title="FA Cup odds: compare UK bookmakers for every round & final",
        desc="Compare FA Cup match odds from 15+ UK bookmakers and exchanges. Understand 90-minute vs to-qualify rules, check live UK bookmaker margins and value prices.",
        lead="The FA Cup produces some of the biggest price swings in English football, especially when Premier League clubs travel to lower-league grounds.",
        league_key=None,
        notes=(
            "Standard match-result (1X2) bets in the FA Cup settle on <b>90 minutes plus stoppage time</b> — "
            "extra time and penalties do not count unless you specifically bet on 'To Qualify' or 'To Lift the Trophy'. "
            "Pitchside Odds compares live 90-minute match odds across 15+ UK bookmakers for the Premier League, Championship and top European leagues; "
            "before placing any FA Cup bet, compare prices across at least three bookmakers because cup margins are often wider than league games."
        ),
        faq=[
            ("Do FA Cup match odds include extra time and penalties?",
             "No. Standard home/draw/away (1X2) FA Cup odds settle on 90 minutes plus stoppage time only. For extra time and penalties, check the 'To Qualify' or 'To Lift the Trophy' market."),
            ("Why do FA Cup odds move so much on matchday?",
             "Managers frequently rotate squads in the FA Cup. Once starting line-ups are announced an hour before kick-off, odds can shift sharply across UK bookmakers and exchanges."),
            ("How can I check whether an FA Cup price is fair?",
             "Paste any bookmaker's home, draw and away odds into our free no-vig fair odds calculator to strip out the bookmaker's margin, or compare current UK bookmaker margins on our live margins table."),
        ],
    ),
    dict(
        slug="carabao-cup-final-odds",
        name="Carabao Cup Final",
        title="Carabao Cup Final odds: Wembley match prices & UK bookmaker comparison",
        desc="Compare Carabao Cup Final (EFL Cup) Wembley odds across UK bookmakers. 90-minute vs to-lift-the-trophy rules, margin checks and betting calculators.",
        lead="The Carabao Cup Final at Wembley is the first major English trophy of the season — and one of the most heavily promoted matches across UK bookmakers.",
        league_key="soccer_epl",
        notes=(
            "Because cup finals are tight, the draw after 90 minutes is often priced much shorter than in regular Premier League matches. "
            "Always double-check whether you're backing a team in the <b>90-minute match result</b> market or the <b>To Lift the Trophy</b> market (which includes extra time and penalties). "
            "Compare Premier League clubs' current UK bookmaker prices below, or check which bookmakers have the tightest margins right now."
        ),
        faq=[
            ("What is the difference between 90-minute odds and 'To Lift the Trophy' in the Carabao Cup Final?",
             "90-minute (1X2) odds cover normal time plus stoppage time only; if the match goes to extra time, the draw wins. 'To Lift the Trophy' covers extra time and penalties as well."),
            ("Which UK bookmakers offer the best odds for big Wembley finals?",
             "Margins tighten around major finals as bookmakers compete for traffic, though gaps still appear between bookmakers. Check our live UK bookmaker margins table to see who currently prices English football sharpest."),
            ("Are Carabao Cup Final sign-up offers worth using?",
             "Read the significant terms carefully: check minimum odds, expiry windows and stake-not-returned (SNR) rules. You can calculate free bet returns with our free bet & lay calculator."),
        ],
    ),
    dict(
        slug="champions-league-knockout-odds",
        name="Champions League Knockout",
        title="Champions League knockout odds: live UK bookmaker comparison",
        desc="Compare UEFA Champions League match odds from 15+ UK bookmakers and exchanges. Live prices for every upcoming Champions League fixture, plus two-legged tie rules.",
        lead="UEFA Champions League nights attract huge liquidity on UK betting exchanges, making margins some of the tightest in club football.",
        league_key="soccer_uefa_champs_league",
        notes=(
            "In two-legged Champions League knockout ties, remember that <b>match odds settle on the 90-minute result of that single leg</b> — "
            "even if a team loses the second leg 1-0 and still advances on aggregate, the 1-0 winner wins the 90-minute match market. "
            "Every upcoming Champions League match priced by UK bookmakers is listed live below."
        ),
        faq=[
            ("How do Champions League knockout match odds settle across two legs?",
             "Each leg is settled independently on its 90-minute score plus stoppage time. To bet on which club reaches the next round over both legs, use the 'To Qualify' market."),
            ("Why are Champions League margins tighter than domestic cup games?",
             "Heavy global trading volume on exchanges like Smarkets and Matchbook keeps prices sharp and forces UK bookmakers to trim their overrounds."),
            ("How often are Champions League odds updated here?",
             "Odds update daily and every hour in the three hours before kick-off when team news and starting XIs move prices most."),
        ],
    ),
    dict(
        slug="championship-playoffs-odds",
        name="Championship Play-Offs",
        title="Championship Play-Offs odds: EFL semi-finals & Wembley final prices",
        desc="Compare EFL Championship and Play-Offs football odds across 15+ UK bookmakers. Live Championship match prices, margin comparisons and Wembley final betting rules.",
        lead="The EFL Championship Play-Offs culminate at Wembley in football's highest-stakes promotion decider — and Championship markets often show wider price gaps between bookmakers than the Premier League.",
        league_key="soccer_efl_champ",
        notes=(
            "Our live margin tracker regularly shows wider overrounds in the Championship than the Premier League, meaning shopping around across UK bookmakers can save several percentage points per bet. "
            "During the play-offs, semi-final legs settle on 90 minutes each, while the Wembley final 1X2 market settles on 90 minutes (separate from 'To Be Promoted'). "
            "Upcoming Championship fixtures currently priced by UK bookmakers are shown below."
        ),
        faq=[
            ("Do Championship Play-Off match odds include extra time?",
             "No. Match-result (1X2) bets on both the two-legged semi-finals and the Wembley final settle on 90 minutes plus stoppage time. Check 'To Reach the Final' or 'To Be Promoted' for extra time and penalties."),
            ("Why does comparing bookmakers matter more in the Championship?",
             "Bookmaker margins are typically wider in the Championship than in the Premier League, creating bigger gaps between the best and worst UK prices on the same fixture."),
            ("Where can I see every Championship team's upcoming odds?",
             "Visit our Championship league page or browse individual club pages in the Teams directory."),
        ],
    ),
]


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
    by_key = {lg["key"]: (lg, items) for lg, items in by_league}
    for t in TOURNAMENTS:
        write_tournament(bp, out_dir, t, by_key)
        urls.append(f"{bp.SITE_URL}{t['slug']}.html")
    urls.extend(write_daily_hubs(bp, out_dir, by_league, today))
    return urls, "".join(links)


def write_daily_hubs(bp, out_dir, by_league, today):
    """Build permanent high-volume SEO hubs: todays-football-odds.html and weekend-football-odds.html."""
    urls = []
    # 1. Today's football odds
    tod_games = sorted(
        ((lg, a) for lg, items in by_league for a in items if bp.uk_time(a["kickoff"]).date() == today),
        key=lambda g: (g[1]["kickoff"], g[0]["name"]),
    )
    tom_date = today + timedelta(days=1)
    tom_games = sorted(
        ((lg, a) for lg, items in by_league for a in items if bp.uk_time(a["kickoff"]).date() == tom_date),
        key=lambda g: (g[1]["kickoff"], g[0]["name"]),
    )
    tod_url = f"{bp.SITE_URL}todays-football-odds.html"
    tod_label = f"{today:%A} {today.day} {today:%B %Y}"
    tod_vals = sorted(((lg, a, i) for lg, a in tod_games for i in range(3) if bp.is_value(a, i) and len(a["books"]) >= 5),
                      key=lambda r: -r[1]["best"][r[2]]["edge"])[:8]
    tod_faq = [
        ("Which football matches are on today?",
         f"There {'is 1 upcoming match' if len(tod_games) == 1 else f'are {len(tod_games)} upcoming matches'} priced for {tod_label} across the Premier League, Championship, Champions League and top European leagues."
         if tod_games else f"All of today's scheduled matches ({tod_label}) have already kicked off or none are scheduled across our 7 leagues. Tomorrow's priced fixtures are listed below."),
        ("How often are today's football odds updated?",
         "Odds are refreshed daily and every hour in the three hours before kick-off when starting line-ups and late team news move prices most."),
        ("Which UK bookmaker has the best football odds today?",
         "No single bookmaker is top price on every match. Tap any fixture to compare 15+ UK bookmakers and exchanges side by side, or check our live UK bookmaker margins table."),
    ]
    tod_ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in tod_faq
    ]}, ensure_ascii=False).replace("</", "<\\/")
    tod_main = (
        f'<section class="mp-card"><h2>Today\'s matches ({len(tod_games)})</h2>{weekend.big_table(bp, tod_games)}'
        f'<p class="muted botw-small" style="margin:8px 0 0">Tap any match to compare all 15+ UK bookmakers and commission-adjusted exchanges.</p></section>'
    ) if tod_games else (
        '<section class="mp-card"><p style="margin:0">No upcoming matches remain to kick off today (match pages retire at kick-off because pre-match odds are out of date). '
        'See tomorrow\'s fixtures below or browse <a href="weekend-football-odds.html">this weekend\'s football odds</a>.</p></section>'
    )
    tom_sec = (
        f'<section class="mp-card"><h2>Tomorrow\'s football odds ({len(tom_games)})</h2>{weekend.big_table(bp, tom_games[:15])}</section>'
    ) if tom_games else ""
    tod_body = f"""    <p class="crumbs"><a href="./">Home</a> › Today's football odds</p>
    {bp.crumbs_ld([("Home", bp.SITE_URL), ("Today's football odds", tod_url)])}
    <script type="application/ld+json">{tod_ld}</script>
    <div class="mp-head"><div><h1>Today's football odds ({today.day} {today:%b %Y})</h1>
      <div class="mp-meta">{tod_label} · best prices from 15+ UK bookmakers &amp; exchanges · updated hourly before kick-off</div></div>
      <div class="mp-actions"><a class="go" href="./">Live odds board</a></div></div>
    {f'<section class="mp-card"><h2>Today\'s value prices</h2>{weekend.value_table(bp, tod_vals)}<p class="muted botw-small" style="margin:8px 0 0">Value means a price is above our fair estimate, never a tip that will win.</p></section>' if tod_vals else ''}
    {tod_main}
    {tom_sec}
    <section class="mp-card"><h2>More odds &amp; tools</h2>
      <p style="margin:0"><a href="weekend-football-odds.html">Weekend football odds</a> · <a href="best-bets.html">Best bets &amp; track record</a> · <a href="bookmaker-margins.html">UK bookmaker margins</a> · <a href="calculators/acca-calculator.html">Acca calculator</a></p>
      {weekend.FOLLOW}
    </section>
    <section class="mp-card"><h2>Today's football odds: questions</h2>
      {''.join(f'<h3 style="margin:12px 0 4px;font-size:15.5px">{bp.esc(q)}</h3><p style="margin:0">{bp.esc(ans)}</p>' for q, ans in tod_faq)}
    </section>
    <section class="mp-card"><p style="margin:0"><b>18+. Please gamble responsibly.</b> Set a budget and never chase losses. Free, confidential help 24/7: 0808 8020 133. <a href="responsible-gambling.html">More help and tools</a>.</p></section>"""
    (out_dir / "todays-football-odds.html").write_text(
        bp.page(
            f"Today's football odds: best UK prices ({today.day} {today:%b %Y}) | {bp.SITE_NAME}",
            f"Compare today's football odds across 15+ UK bookmakers and exchanges for {tod_label}. Best home, draw and away prices updated hourly before kick-off.",
            tod_url, tod_body, "./",
        ),
        encoding="utf-8",
    )
    urls.append(tod_url)

    # 2. This weekend's football odds
    start, end, _ = weekend.window(bp)
    wk_games = sorted(
        ((lg, a) for lg, items in by_league for a in items if start <= bp.uk_time(a["kickoff"]) < end),
        key=lambda g: (g[1]["kickoff"], g[0]["name"]),
    )
    wk_url = f"{bp.SITE_URL}weekend-football-odds.html"
    last_d = end - timedelta(days=1)
    wk_dates = f"{start:%a} {start.day} {start:%b} – {last_d:%a} {last_d.day} {last_d:%b %Y}"
    rank = {k: n for n, k in enumerate(weekend.PRIORITY)}
    wk_leagues = sorted({lg["key"]: lg for lg, _ in wk_games}.values(), key=lambda lg: rank.get(lg["key"], 99))
    wk_tables = "".join(
        f'<section class="mp-card"><h2>{bp.esc(lg["name"])} weekend odds</h2>'
        f'{weekend.big_table(bp, [(l, a) for l, a in wk_games if l["key"] == lg["key"]])}</section>'
        for lg in wk_leagues
    )
    wk_faq = [
        ("Which weekend football matches are compared?",
         f"We compare all {len(wk_games)} upcoming Friday–Sunday matches across the Premier League, Championship, La Liga, Serie A, Bundesliga and Ligue 1 ({wk_dates})."
         if wk_games else "Weekend match odds appear here as soon as UK bookmakers price Friday–Sunday fixtures, usually by Tuesday."),
        ("Where can I see this weekend's Bet of the Weekend?",
         "Our mathematical Bet of the Weekend pick (locked every Friday morning with a complete public track record) lives on our Best Bets page."),
        ("How do I compare a weekend accumulator across UK bookmakers?",
         "Use the live bet slip on the Pitchside Odds home page to compare full combined accumulator odds across every UK bookmaker that prices all your legs."),
    ]
    wk_ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in wk_faq
    ]}, ensure_ascii=False).replace("</", "<\\/")
    wk_body = f"""    <p class="crumbs"><a href="./">Home</a> › Weekend football odds</p>
    {bp.crumbs_ld([("Home", bp.SITE_URL), ("Weekend football odds", wk_url)])}
    <script type="application/ld+json">{wk_ld}</script>
    <div class="mp-head"><div><h1>Weekend football odds</h1>
      <div class="mp-meta">{wk_dates} · {len(wk_games)} upcoming matches · best prices from 15+ UK bookmakers &amp; exchanges</div></div>
      <div class="mp-actions"><a class="go" href="best-bets.html">Best bets &amp; acca compare</a></div></div>
    {wk_tables or '<section class="mp-card"><p style="margin:0">No Friday–Sunday fixtures are priced yet — check <a href="matches.html">all upcoming matches</a> or <a href="todays-football-odds.html">today\'s football odds</a>.</p></section>'}
    <section class="mp-card"><h2>Weekend tools</h2>
      <p style="margin:0"><a href="best-bets.html">Bet of the Weekend &amp; public record</a> · <a href="todays-football-odds.html">Today's football odds</a> · <a href="bookmaker-margins.html">UK bookmaker margins</a> · <a href="calculators/acca-calculator.html">Free acca calculator</a></p>
      {weekend.FOLLOW}
    </section>
    <section class="mp-card"><h2>Weekend football odds: questions</h2>
      {''.join(f'<h3 style="margin:12px 0 4px;font-size:15.5px">{bp.esc(q)}</h3><p style="margin:0">{bp.esc(ans)}</p>' for q, ans in wk_faq)}
    </section>
    <section class="mp-card"><p style="margin:0"><b>18+. Please gamble responsibly.</b> Set a budget before the weekend and stick to it. Free, confidential help 24/7: 0808 8020 133. <a href="responsible-gambling.html">More help and tools</a>.</p></section>"""
    (out_dir / "weekend-football-odds.html").write_text(
        bp.page(
            f"Weekend football odds: best UK prices ({start.day}–{last_d.day} {last_d:%b}) | {bp.SITE_NAME}",
            f"Compare weekend football odds ({wk_dates}) across 15+ UK bookmakers for {len(wk_games)} Premier League, Championship and European matches.",
            wk_url, wk_body, "./",
        ),
        encoding="utf-8",
    )
    urls.append(wk_url)
    return urls


def write_tournament(bp, out_dir, t, by_key):
    url = f"{bp.SITE_URL}{t['slug']}.html"
    lg_tuple = by_key.get(t["league_key"]) if t["league_key"] else None
    games = [(lg_tuple[0], a) for a in lg_tuple[1][:12]] if lg_tuple and lg_tuple[1] else []
    faq_ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in t["faq"]]}, ensure_ascii=False).replace("</", "<\\/")
    table_sec = (
        f'<section class="mp-card"><h2>Upcoming {bp.esc(lg_tuple[0]["name"])} odds</h2>{weekend.big_table(bp, games)}'
        f'<p class="muted botw-small" style="margin:8px 0 0">Tap any match to compare every UK bookmaker. '
        f'<a href="league/{bp.league_slug(lg_tuple[0])}.html">See full {bp.esc(lg_tuple[0]["name"])} table →</a></p></section>'
    ) if games else (
        '<section class="mp-card"><p style="margin:0">Live match prices appear here as soon as bookmakers price the next round. '
        'Meanwhile, compare live <a href="league/premier-league.html">Premier League odds</a>, '
        '<a href="league/championship.html">Championship odds</a> and <a href="best-bets.html">this weekend\'s best bets</a>.</p></section>'
    )
    others = " · ".join(
        f'<a href="{o["slug"]}.html">{bp.esc(o["name"])} odds</a>' for o in TOURNAMENTS if o is not t
    ) + ' · <a href="boxing-day-odds.html">Boxing Day odds</a> · <a href="new-years-day-odds.html">New Year\'s Day odds</a>'
    body = f"""    <p class="crumbs"><a href="./">Home</a> › {bp.esc(t["name"])} odds</p>
    {bp.crumbs_ld([("Home", bp.SITE_URL), (f"{t['name']} odds", url)])}
    <script type="application/ld+json">{faq_ld}</script>
    <div class="mp-head"><div><h1>{bp.esc(t["name"])} football odds</h1>
      <div class="mp-meta">Compare 15+ UK bookmakers &amp; exchanges · updated daily and hourly on matchdays</div></div>
      <div class="mp-actions"><button class="share-btn" data-share data-title="{bp.esc(t['name'])} football odds">Share</button></div></div>
    <section class="mp-card"><p style="margin:0">{bp.esc(t["lead"])}</p><p style="margin:10px 0 0">{t["notes"]}</p></section>
    {table_sec}
    <section class="mp-card"><h2>Tools &amp; live margin data</h2>
      <p style="margin:0">Check which UK bookmakers offer the highest payouts right now on our <a href="bookmaker-margins.html">live UK bookmaker margins table</a>, or calculate accumulators, each-way returns and fair odds with our <a href="calculators/">free betting calculators</a>.</p>
      {weekend.FOLLOW}
    </section>
    <section class="mp-card"><h2>{bp.esc(t["name"])} odds: questions</h2>
      {''.join(f'<h3 style="margin:14px 0 4px;font-size:16px">{bp.esc(q)}</h3><p style="margin:0">{bp.esc(a)}</p>' for q, a in t["faq"])}
    </section>
    <section class="mp-card"><h2>More big football events</h2><p style="margin:0">{others}</p></section>
    <section class="mp-card"><p style="margin:0"><b>18+. Please gamble responsibly.</b> Set a budget before kick-off and never chase losses. Free, confidential help 24/7: 0808 8020 133. <a href="responsible-gambling.html">More help and tools</a>.</p></section>"""
    (out_dir / f"{t['slug']}.html").write_text(
        bp.page(f"{t['title']} | {bp.SITE_NAME}", t["desc"], url, body, "./"), encoding="utf-8")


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
    lead = (f"{blurb} We compare {bp.esc(name)} odds from 15+ UK bookmakers and exchanges for all {count} matches "
            f"on {nice}, so you can see the best price for every result in one place.") if count else blurb
    faq = [
        (f"When are the {name} {year} football matches?",
         f"{name} {year} is {nice}. " + (f"We have odds for {count} matches in the {', '.join(leagues)}, kicking off from "
                                         f"{bp.uk_time(games[0][1]['kickoff']):%H:%M} UK time." if count else
                                         "Kick-off times appear here once bookmakers price the matches.")),
        (f"Where can I find the best {name} odds?",
         f"This page shows the best price from 15+ UK bookmakers and exchanges for every {name} match, updated daily "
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
      <div class="mp-meta">{nice} · {count} matches · best prices from 15+ UK bookmakers · updated hourly before kick-off</div></div>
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
    title = f"{name} football fixtures and odds {year}: kick-off times and best prices | {bp.SITE_NAME}"
    desc = (f"{name} {year} football fixtures with kick-off times and the best odds for all {count} matches ({', '.join(leagues)}) from 15+ UK bookmakers, plus value bets. Updated hourly."
            if count else f"{name} {year} football odds from 15+ UK bookmakers: best prices for every match, plus value bets.")
    og = games[0][1].get("og") if games else None
    (out_dir / f"{slug}.html").write_text(bp.page(title, desc, url, body, "./", og), encoding="utf-8")
