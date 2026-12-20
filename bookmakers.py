"""Live UK bookmaker margins table (bookmaker-margins.html) and individual review pages (bookmakers/*.html).

Built by build_pages.py on every publish from the same live odds already fetched in data/*.json.
Shows which UK bookmakers and betting exchanges currently offer the tightest margins (highest
payouts) and most frequent best prices across all seven leagues, with an evergreen review page
for each UK bookmaker/exchange backed by live payout statistics.
"""

RG_ROOT = """      <div class="callout warn">
        <p style="margin:0"><b>18+ only. Betting should be entertainment, not a way to make money.</b> Lower margins mean better prices on average, never a promise of profit. Free, confidential help: 0808 8020 133, 24/7. <a href="{root}responsible-gambling.html">More help and tools</a>.</p>
      </div>"""

FOLLOW = ('<p class="follow-x">Get the Bet of the Weekend every Friday and the result every Monday: follow '
          '<a href="https://x.com/Pitchsideodds" target="_blank" rel="noopener me"><b>@Pitchsideodds</b> on X</a> or join us '
          '<a href="https://t.me/pitchsideodds" target="_blank" rel="noopener me">on <b>Telegram</b></a>.</p>'
          '<section class="nl-box" data-newsletter></section>')


def build(bp, out_dir, by_league, fetched):
    """Write bookmaker-margins.html and bookmakers/*.html into out_dir. Returns list of sitemap URLs."""
    url = f"{bp.SITE_URL}bookmaker-margins.html"
    stats = {}
    league_rows = []
    total_matches = 0
    all_trad_payouts = []

    for league, items in by_league:
        if not items:
            continue
        total_matches += len(items)
        lg_single_payouts = []
        lg_best_payouts = []
        is_epl = league["key"] == "soccer_epl"

        for a in items:
            lg_best_payouts.append(a["payout"])
            trad = [b for b in a["books"] if not b["commission"]]
            best_trad = [max(b["prices"][i] for b in trad) for i in range(3)] if trad else [0, 0, 0]

            for b in a["books"]:
                p = 1.0 / (1.0 + b["margin"])
                if not b["commission"]:
                    lg_single_payouts.append(p)
                    all_trad_payouts.append(p)
                st = stats.setdefault(b["key"], {
                    "key": b["key"],
                    "title": b["title"],
                    "slug": bp.slug(b["title"]),
                    "commission": b["commission"],
                    "margins": [],
                    "payouts": [],
                    "epl_payouts": [],
                    "by_league": {},
                    "best_all": 0,
                    "best_trad": 0,
                    "outcomes": 0,
                    "top_picks": [],  # (kickoff, league, a, outcome_idx, price)
                })
                st["margins"].append(b["margin"])
                st["payouts"].append(p)
                st["by_league"].setdefault(league["key"], {"league": league, "payouts": [], "margins": []})
                st["by_league"][league["key"]]["payouts"].append(p)
                st["by_league"][league["key"]]["margins"].append(b["margin"])
                if is_epl:
                    st["epl_payouts"].append(p)
                st["outcomes"] += 3
                for i in range(3):
                    is_best_all = b["prices"][i] == a["best"][i]["price"]
                    is_best_trad = (not b["commission"]) and (b["prices"][i] == best_trad[i])
                    if is_best_all:
                        st["best_all"] += 1
                    if is_best_trad:
                        st["best_trad"] += 1
                    if is_best_all or is_best_trad:
                        st["top_picks"].append((a["kickoff"], league, a, i, b["prices"][i]))

        if lg_single_payouts:
            avg_single = sum(lg_single_payouts) / len(lg_single_payouts)
            avg_best = sum(lg_best_payouts) / len(lg_best_payouts)
            avg_margin = (1.0 / avg_single) - 1.0
            league_rows.append((league, len(items), avg_single, avg_margin, avg_best))

    uk_avg_payout = (sum(all_trad_payouts) / len(all_trad_payouts)) if all_trad_payouts else 0.93

    books_list = []
    ex_list = []
    for st in stats.values():
        n = len(st["payouts"])
        if n < 1:
            continue
        row = {
            "key": st["key"],
            "title": st["title"],
            "slug": st["slug"],
            "commission": st["commission"],
            "matches": n,
            "payout": sum(st["payouts"]) / n,
            "margin": sum(st["margins"]) / n,
            "epl_payout": (sum(st["epl_payouts"]) / len(st["epl_payouts"])) if st["epl_payouts"] else None,
            "best_all_rate": st["best_all"] / st["outcomes"],
            "best_trad_rate": st["best_trad"] / st["outcomes"],
            "by_league": st["by_league"],
            "top_picks": sorted(st["top_picks"], key=lambda x: x[0]),
        }
        (ex_list if st["commission"] else books_list).append(row)

    books_list.sort(key=lambda r: (-r["payout"], -r["best_trad_rate"], r["title"]))
    ex_list.sort(key=lambda r: (-r["payout"], r["title"]))
    league_rows.sort(key=lambda x: -x[2])

    def fmt_epl(v):
        return bp.pct(v, 2) if v is not None else "–"

    book_tr = []
    for rank, r in enumerate(books_list, 1):
        r["rank"] = rank
        cls = ' class="top"' if rank <= 3 else ""
        book_tr.append(
            f'<tr><td class="muted">{rank}</td><td><a href="bookmakers/{r["slug"]}.html"><b>{bp.esc(r["title"])}</b></a></td>'
            f'<td{cls}>{bp.pct(r["payout"], 2)}</td>'
            f'<td>{bp.pct(r["margin"], 2)}</td>'
            f'<td>{bp.pct(r["best_trad_rate"], 1)}</td>'
            f'<td>{fmt_epl(r["epl_payout"])}</td>'
            f'<td class="muted">{r["matches"]}</td></tr>'
        )

    ex_tr = []
    for rank, r in enumerate(ex_list, 1):
        r["rank"] = rank
        ex_tr.append(
            f'<tr><td><a href="bookmakers/{r["slug"]}.html"><b>{bp.esc(r["title"])}</b></a> <small class="extag">{bp.pct(r["commission"], 0)} comm</small></td>'
            f'<td class="top">{bp.pct(r["payout"], 2)}</td>'
            f'<td>{bp.pct(r["margin"], 2)}</td>'
            f'<td>{bp.pct(r["best_all_rate"], 1)}</td>'
            f'<td>{fmt_epl(r["epl_payout"])}</td>'
            f'<td class="muted">{r["matches"]}</td></tr>'
        )

    lg_tr = []
    for lg, count, avg_single, avg_margin, avg_best in league_rows:
        gain = (avg_best - avg_single) * 100
        lg_tr.append(
            f'<tr><td><a href="league/{bp.league_slug(lg)}.html"><b>{bp.esc(lg["name"])}</b></a></td>'
            f'<td class="muted">{count}</td>'
            f'<td>{bp.pct(avg_single, 2)}</td>'
            f'<td>{bp.pct(avg_margin, 2)}</td>'
            f'<td class="top">{bp.pct(avg_best, 2)}</td>'
            f'<td class="muted">+{gain:.2f} pts</td></tr>'
        )

    if books_list:
        top_b = books_list[0]
        low_b = books_list[-1]
        gap = (top_b["payout"] - low_b["payout"]) * 100
        most_best = max(books_list, key=lambda r: r["best_trad_rate"])
        summary_cards = f"""      <div class="calc-kpis" style="margin:16px 0">
        <div class="calc-kpi"><span>Highest-payout bookmaker</span><b class="good">{bp.esc(top_b['title'])} ({bp.pct(top_b['payout'], 1)})</b></div>
        <div class="calc-kpi"><span>Most frequent best price</span><b>{bp.esc(most_best['title'])} ({bp.pct(most_best['best_trad_rate'], 1)})</b></div>
        <div class="calc-kpi"><span>Best vs worst payout gap</span><b>{gap:.2f} percentage points</b></div>
        <div class="calc-kpi"><span>Matches analysed</span><b>{total_matches} upcoming</b></div>
      </div>"""
        takeaway = (
            f"Across <b>{total_matches} upcoming football matches</b>, <a href=\"bookmakers/{top_b['slug']}.html\"><b>{bp.esc(top_b['title'])}</b></a> currently has "
            f"the highest average payout among traditional UK bookmakers at <b>{bp.pct(top_b['payout'], 2)}</b> "
            f"({bp.pct(top_b['margin'], 2)} margin), compared with <b>{bp.pct(low_b['payout'], 2)}</b> "
            f"({bp.pct(low_b['margin'], 2)} margin) at the highest-margin bookmaker — a gap of <b>{gap:.2f} percentage points</b> "
            f"on the exact same fixtures. Tap any bookmaker name for its live review and current best prices."
        )
    else:
        summary_cards = ""
        takeaway = "Live margin statistics appear here as soon as upcoming fixtures are priced."

    faq_ld = bp.json.dumps({
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": "Which UK bookmaker has the lowest football betting margins?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": (
                        f"Based on our live check of {total_matches} upcoming football matches, "
                        f"{books_list[0]['title']} currently offers the highest average payout among traditional UK bookmakers "
                        f"at {bp.pct(books_list[0]['payout'], 2)} ({bp.pct(books_list[0]['margin'], 2)} margin). "
                        f"Margins move daily, so this table updates automatically with every odds refresh."
                    ) if books_list else "This table updates automatically with every odds refresh."
                },
            },
            {
                "@type": "Question",
                "name": "What is bookmaker payout percentage (overround)?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "Payout percentage shows how much of every £100 staked returns to bettors on average. A 95% payout equals a 5.26% bookmaker margin (overround). Higher payout means better odds."
                },
            },
            {
                "@type": "Question",
                "name": "Are betting exchange commissions included in this comparison?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "Yes. Standard UK exchange commissions (Betfair Exchange 5%, Smarkets 2%, Matchbook 2%) are deducted from exchange prices before calculating payout and margin so the comparison with traditional bookmakers is fair."
                },
            },
        ],
    }, ensure_ascii=False).replace("</", "<\\/")

    body = f"""    <p class="crumbs"><a href="./">Home</a> › UK bookmaker margins</p>
    {bp.crumbs_ld([("Home", bp.SITE_URL), ("UK bookmaker margins", url)])}
    <script type="application/ld+json">{faq_ld}</script>
    <article class="doc">
      <h1>UK bookmaker football margins &amp; payouts (live)</h1>
      <p class="lead">Which UK bookmakers actually offer the sharpest football odds? This table recalculates automatically from live match-result (1X2) odds across the Premier League, Championship, Champions League and top European leagues. Updated {bp.when(fetched, True)} UK time.</p>
      {summary_cards}
      <p>{takeaway}</p>

      <h2>UK bookmakers ranked by average payout</h2>
      <p class="muted" style="margin-top:0">Higher payout (lower margin) means better odds on average. "Best-price %" is how often a bookmaker matches or beats every other traditional bookmaker on home, draw or away. Tap any bookmaker for its full review and league breakdown.</p>
      <div style="overflow-x:auto">
        <table class="books">
          <thead><tr><th>#</th><th>Bookmaker</th><th>Avg payout</th><th>Avg margin</th><th>Best-price %</th><th>Premier League</th><th>Matches</th></tr></thead>
          <tbody>{''.join(book_tr) or '<tr><td colspan="7" class="muted">No bookmaker data yet.</td></tr>'}</tbody>
        </table>
      </div>

      <h2>Betting exchanges (after standard UK commission)</h2>
      <p class="muted" style="margin-top:0">Exchange back prices are adjusted for standard commission (Betfair 5%, Smarkets 2%, Matchbook 2%). "Best-price %" here compares against every bookmaker and exchange.</p>
      <div style="overflow-x:auto">
        <table class="books">
          <thead><tr><th>Exchange</th><th>Avg payout</th><th>Avg margin</th><th>Best-price %</th><th>Premier League</th><th>Matches</th></tr></thead>
          <tbody>{''.join(ex_tr) or '<tr><td colspan="6" class="muted">No exchange data yet.</td></tr>'}</tbody>
        </table>
      </div>

      <h2>Average payouts by league (shopping around vs one bookmaker)</h2>
      <p class="muted" style="margin-top:0">Big leagues like the Premier League tend to have tighter margins than lower or smaller leagues. Comparing across bookmakers adds several percentage points of payout in every league.</p>
      <div style="overflow-x:auto">
        <table class="books">
          <thead><tr><th>League</th><th>Matches</th><th>Avg 1 bookmaker</th><th>Avg margin</th><th>Best combined</th><th>Comparison gain</th></tr></thead>
          <tbody>{''.join(lg_tr) or '<tr><td colspan="6" class="muted">No league data yet.</td></tr>'}</tbody>
        </table>
      </div>

      <h2>How we calculate these numbers</h2>
      <ul>
        <li><b>Margin (overround):</b> sum of (1 ÷ decimal odds) across home, draw and away, minus 1.</li>
        <li><b>Payout:</b> 1 ÷ (1 + margin). A 96% payout means the bookmaker's built-in margin is about 4.17%.</li>
        <li><b>Minimum sample:</b> a bookmaker must price at least 3 upcoming matches to appear in the table.</li>
        <li><b>Check any match yourself:</b> paste any bookmaker's prices into our <a href="calculators/no-vig-calculator.html">free no-vig &amp; margin calculator</a>.</li>
      </ul>
      <p><b>Citing this data:</b> journalists, bloggers and podcasters are welcome to quote figures from this page with a link to <code>https://pitchsideodds.com/bookmaker-margins.html</code>. You can also browse all <a href="bookmakers/">UK bookmaker odds reviews</a> or embed live odds with our <a href="widget.html">free odds widget</a>.</p>
{RG_ROOT.format(root="")}
      {FOLLOW}
      <p><a class="go" href="./">Compare live football odds</a></p>
    </article>"""

    desc = (
        f"Live comparison of UK football bookmaker margins and payout percentages across {total_matches} upcoming matches. "
        f"See which UK bookmakers offer the highest payouts and most frequent best prices."
    )
    (out_dir / "bookmaker-margins.html").write_text(
        bp.page(f"UK bookmaker margins & payouts league table | {bp.SITE_NAME}", desc, url, body, ""),
        encoding="utf-8",
    )

    urls = [url]
    urls.extend(_build_reviews(bp, out_dir, books_list, ex_list, uk_avg_payout, fetched))
    return urls


def _build_reviews(bp, out_dir, books_list, ex_list, uk_avg_payout, fetched):
    """Write bookmakers/index.html and bookmakers/<slug>.html for every UK bookmaker & exchange."""
    bdir = out_dir / "bookmakers"
    bdir.mkdir(parents=True, exist_ok=True)
    base = f"{bp.SITE_URL}bookmakers/"
    all_entries = books_list + ex_list
    urls = [base]

    for r in all_entries:
        page_url = f"{base}{r['slug']}.html"
        is_ex = bool(r["commission"])
        diff_pts = (r["payout"] - uk_avg_payout) * 100
        diff_txt = f"{abs(diff_pts):.2f} percentage points {'above' if diff_pts >= 0 else 'below'} the UK bookmaker average ({bp.pct(uk_avg_payout, 2)})"
        rate = r["best_all_rate"] if is_ex else r["best_trad_rate"]
        rate_label = "Best price (all books & exchanges)" if is_ex else "Best price (UK bookmakers)"
        rank_txt = f"#{r['rank']} of {len(books_list)} UK bookmakers" if not is_ex else f"Exchange ({bp.pct(r['commission'], 0)} commission)"

        aff = bp.AFFILIATE.get(r["key"])
        site_link = aff or bp.BOOK_SITES.get(r["key"], "")
        rel = "sponsored nofollow noopener" if aff else "nofollow noopener"
        visit_btn = f'<p><a class="go" href="{bp.esc(site_link)}" target="_blank" rel="{rel}">Visit {bp.esc(r["title"])}</a></p>' if site_link else ""

        lg_breakdown = []
        for lg_data in sorted(r["by_league"].values(), key=lambda x: -(sum(x["payouts"]) / len(x["payouts"]))):
            lg = lg_data["league"]
            lp = sum(lg_data["payouts"]) / len(lg_data["payouts"])
            lm = sum(lg_data["margins"]) / len(lg_data["margins"])
            lg_breakdown.append(
                f'<tr><td><a href="../league/{bp.league_slug(lg)}.html"><b>{bp.esc(lg["name"])}</b></a></td>'
                f'<td>{bp.pct(lp, 2)}</td><td>{bp.pct(lm, 2)}</td><td class="muted">{len(lg_data["payouts"])}</td></tr>'
            )

        seen_matches = set()
        pick_rows = []
        for ko, lg, a, i, price in r["top_picks"]:
            if a["slug"] in seen_matches:
                continue
            seen_matches.add(a["slug"])
            sel = "Draw" if i == 1 else f"{a['names'][i]} win"
            pick_rows.append(
                f'<tr><td class="lt-when">{bp.when(ko)}</td>'
                f'<td><a href="../match/{a["slug"]}.html">{bp.esc(a["names"][0])} v {bp.esc(a["names"][2])}</a></td>'
                f'<td>{bp.esc(sel)}</td>'
                f'<td class="top"><b>{price:.2f}</b> <small class="muted">({bp.frac(price)})</small></td></tr>'
            )
            if len(pick_rows) >= 10:
                break

        verdict = (
            f"{bp.esc(r['title'])} is a UK betting exchange. After deducting its standard {bp.pct(r['commission'], 0)} commission on winnings, "
            f"its average football payout sits at <b>{bp.pct(r['payout'], 2)}</b> across {r['matches']} upcoming matches — {diff_txt}. "
            f"Exchanges don't offer traditional multi-leg accumulators, but they regularly provide the sharpest single-match prices on big leagues."
        ) if is_ex else (
            f"Across <b>{r['matches']} upcoming football matches</b>, {bp.esc(r['title'])} currently averages a <b>{bp.pct(r['payout'], 2)} payout</b> "
            f"({bp.pct(r['margin'], 2)} margin), which is <b>{diff_txt}</b>. It matches or beats every other traditional UK bookmaker on "
            f"<b>{bp.pct(rate, 1)}</b> of match outcomes. Always check the live comparison table before betting — even sharp bookmakers aren't top price on every match."
        )

        others = " · ".join(
            f'<a href="{o["slug"]}.html">{bp.esc(o["title"])}</a>'
            for o in all_entries if o is not r
        )

        faq_ld = bp.json.dumps({
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": f"Are {r['title']}'s football odds competitive?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": f"Based on {r['matches']} upcoming football matches checked on Pitchside Odds, {r['title']} currently averages a {bp.pct(r['payout'], 2)} payout ({bp.pct(r['margin'], 2)} margin), which is {diff_txt}.",
                    },
                },
                {
                    "@type": "Question",
                    "name": f"How often does {r['title']} offer the best football price?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": f"Across the upcoming fixtures it prices right now, {r['title']} offers the joint-best or outright-best price on {bp.pct(rate, 1)} of home, draw and away outcomes.",
                    },
                },
            ],
        }, ensure_ascii=False).replace("</", "<\\/")

        body = f"""    <p class="crumbs"><a href="../">Home</a> › <a href="./">Bookmakers</a> › {bp.esc(r["title"])}</p>
    {bp.crumbs_ld([("Home", bp.SITE_URL), ("Bookmakers", base), (r["title"], page_url)])}
    <script type="application/ld+json">{faq_ld}</script>
    <article class="doc">
      <h1>{bp.esc(r["title"])} football odds review &amp; live margins</h1>
      <p class="lead">Independent, data-backed look at {bp.esc(r["title"])}'s live UK football pricing across {r["matches"]} upcoming matches. Updated {bp.when(fetched, True)} UK time.</p>

      <div class="calc-kpis" style="margin:16px 0">
        <div class="calc-kpi"><span>Current standing</span><b>{rank_txt}</b></div>
        <div class="calc-kpi"><span>Average payout</span><b class="{'good' if diff_pts >= 0 else ''}">{bp.pct(r['payout'], 2)}</b></div>
        <div class="calc-kpi"><span>Average margin</span><b>{bp.pct(r['margin'], 2)}</b></div>
        <div class="calc-kpi"><span>{rate_label}</span><b>{bp.pct(rate, 1)}</b></div>
      </div>

      <h2>Live pricing verdict</h2>
      <p>{verdict}</p>
      {visit_btn}

      <h2>{bp.esc(r["title"])} payouts by competition</h2>
      <div style="overflow-x:auto">
        <table class="books">
          <thead><tr><th>Competition</th><th>Avg payout</th><th>Avg margin</th><th>Matches</th></tr></thead>
          <tbody>{''.join(lg_breakdown)}</tbody>
        </table>
      </div>

      {f'''<h2>Current top football prices at {bp.esc(r["title"])}</h2>
      <p class="muted" style="margin-top:0">Upcoming matches where {bp.esc(r["title"])} currently matches or beats the UK market on match result (1X2). Prices move quickly.</p>
      <div style="overflow-x:auto">
        <table class="books">
          <thead><tr><th>Kick-off (UK)</th><th>Match</th><th>Outcome</th><th>Price</th></tr></thead>
          <tbody>{"".join(pick_rows)}</tbody>
        </table>
      </div>''' if pick_rows else ''}

      <h2>Compare with other UK bookmakers</h2>
      <p>See the full side-by-side <a href="../bookmaker-margins.html">UK bookmaker margins league table</a>, or check another bookmaker's live numbers:</p>
      <p>{others}</p>
{RG_ROOT.format(root="../")}
      {FOLLOW}
      <p><a class="go" href="../">Compare live football odds</a></p>
    </article>"""

        desc = (
            f"{r['title']} UK football odds review: live {bp.pct(r['payout'], 2)} average payout ({bp.pct(r['margin'], 2)} margin) "
            f"across {r['matches']} upcoming matches, best-price frequency ({bp.pct(rate, 1)}) and Premier League comparison."
        )
        (bdir / f"{r['slug']}.html").write_text(
            bp.page(f"{r['title']} football odds review & margins | {bp.SITE_NAME}", desc, page_url, body, "../"),
            encoding="utf-8",
        )
        urls.append(page_url)

    cards = "".join(
        f'<li><a href="{r["slug"]}.html"><b>{bp.esc(r["title"])}</b></a> '
        f'<span class="muted">· {bp.pct(r["payout"], 2)} payout ({bp.pct(r["margin"], 2)} margin) · {r["matches"]} matches</span>'
        f'<br><small>{"Betting exchange (after " + bp.pct(r["commission"], 0) + " commission)" if r["commission"] else f"Ranked #{r["rank"]} of {len(books_list)} UK bookmakers · Best price on {bp.pct(r["best_trad_rate"], 1)} of outcomes"}.</small></li>'
        for r in all_entries
    )
    hub = f"""    <p class="crumbs"><a href="../">Home</a> › UK bookmakers</p>
    {bp.crumbs_ld([("Home", bp.SITE_URL), ("UK bookmakers", base)])}
    <article class="doc">
      <h1>UK bookmaker &amp; exchange football odds reviews</h1>
      <p class="lead">Independent reviews based purely on live football odds data — average payout %, margin %, Premier League pricing and how often each UK bookmaker actually offers the top price. Updated {bp.when(fetched, True)} UK time.</p>
      <p>Want the full side-by-side ranking in one table? See the <a href="../bookmaker-margins.html"><b>live UK bookmaker margins league table</b></a>.</p>
      <ul class="guide-list">{cards}</ul>
{RG_ROOT.format(root="../")}
      {FOLLOW}
      <p><a class="go" href="../">Compare live football odds</a></p>
    </article>"""
    (bdir / "index.html").write_text(
        bp.page(
            f"UK bookmaker football odds reviews & live payouts | {bp.SITE_NAME}",
            "Data-backed UK football bookmaker reviews ranked by live average payout percentage, margin and best-price frequency across 20+ UK bookmakers and exchanges.",
            base, hub, "../",
        ),
        encoding="utf-8",
    )
    return urls
