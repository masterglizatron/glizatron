"""Live UK bookmaker margins and payouts league table (bookmaker-margins.html).

Built by build_pages.py on every publish from the same live odds already fetched in data/*.json.
Shows which UK bookmakers and betting exchanges currently offer the tightest margins (highest
payouts) and most frequent best prices across all seven leagues.
"""

RG = """      <div class="callout warn">
        <p style="margin:0"><b>18+ only. Betting should be entertainment, not a way to make money.</b> Lower margins mean better prices on average, never a promise of profit. Free, confidential help: 0808 8020 133, 24/7. <a href="responsible-gambling.html">More help and tools</a>.</p>
      </div>"""

FOLLOW = ('<p class="follow-x">Get the Bet of the Weekend every Friday and the result every Monday: follow '
          '<a href="https://x.com/Pitchsideodds" target="_blank" rel="noopener me"><b>@Pitchsideodds</b> on X</a> or join us '
          '<a href="https://t.me/pitchsideodds" target="_blank" rel="noopener me">on <b>Telegram</b></a>.</p>')


def build(bp, out_dir, by_league, fetched):
    """Write bookmaker-margins.html into out_dir. Returns sitemap URL."""
    url = f"{bp.SITE_URL}bookmaker-margins.html"
    stats = {}
    league_rows = []
    total_matches = 0

    for league, items in by_league:
        if not items:
            continue
        total_matches += len(items)
        lg_single_payouts = []
        lg_best_payouts = []
        is_epl = league["key"] == "soccer_epl"

        for a in items:
            lg_best_payouts.append(a["payout"])
            # Best price per outcome across traditional bookmakers (excluding exchanges)
            trad = [b for b in a["books"] if not b["commission"]]
            best_trad = [max(b["prices"][i] for b in trad) for i in range(3)] if trad else [0, 0, 0]

            for b in a["books"]:
                p = 1.0 / (1.0 + b["margin"])
                if not b["commission"]:
                    lg_single_payouts.append(p)
                st = stats.setdefault(b["key"], {
                    "key": b["key"],
                    "title": b["title"],
                    "commission": b["commission"],
                    "margins": [],
                    "payouts": [],
                    "epl_payouts": [],
                    "best_all": 0,
                    "best_trad": 0,
                    "outcomes": 0,
                })
                st["margins"].append(b["margin"])
                st["payouts"].append(p)
                if is_epl:
                    st["epl_payouts"].append(p)
                st["outcomes"] += 3
                for i in range(3):
                    if b["prices"][i] == a["best"][i]["price"]:
                        st["best_all"] += 1
                    if not b["commission"] and b["prices"][i] == best_trad[i]:
                        st["best_trad"] += 1

        if lg_single_payouts:
            avg_single = sum(lg_single_payouts) / len(lg_single_payouts)
            avg_best = sum(lg_best_payouts) / len(lg_best_payouts)
            avg_margin = (1.0 / avg_single) - 1.0
            league_rows.append((league, len(items), avg_single, avg_margin, avg_best))

    books_list = []
    ex_list = []
    for st in stats.values():
        n = len(st["payouts"])
        if n < 3:
            continue
        row = {
            "key": st["key"],
            "title": st["title"],
            "commission": st["commission"],
            "matches": n,
            "payout": sum(st["payouts"]) / n,
            "margin": sum(st["margins"]) / n,
            "epl_payout": (sum(st["epl_payouts"]) / len(st["epl_payouts"])) if st["epl_payouts"] else None,
            "best_all_rate": st["best_all"] / st["outcomes"],
            "best_trad_rate": st["best_trad"] / st["outcomes"],
        }
        (ex_list if st["commission"] else books_list).append(row)

    books_list.sort(key=lambda r: (-r["payout"], -r["best_trad_rate"], r["title"]))
    ex_list.sort(key=lambda r: (-r["payout"], r["title"]))
    league_rows.sort(key=lambda x: -x[2])

    def fmt_epl(v):
        return bp.pct(v, 2) if v is not None else "–"

    book_tr = []
    for rank, r in enumerate(books_list, 1):
        cls = ' class="top"' if rank <= 3 else ""
        book_tr.append(
            f'<tr><td class="muted">{rank}</td><td><b>{bp.esc(r["title"])}</b></td>'
            f'<td{cls}>{bp.pct(r["payout"], 2)}</td>'
            f'<td>{bp.pct(r["margin"], 2)}</td>'
            f'<td>{bp.pct(r["best_trad_rate"], 1)}</td>'
            f'<td>{fmt_epl(r["epl_payout"])}</td>'
            f'<td class="muted">{r["matches"]}</td></tr>'
        )

    ex_tr = []
    for r in ex_list:
        ex_tr.append(
            f'<tr><td><b>{bp.esc(r["title"])}</b> <small class="extag">{bp.pct(r["commission"], 0)} comm</small></td>'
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
            f"Across <b>{total_matches} upcoming football matches</b>, <b>{bp.esc(top_b['title'])}</b> currently has "
            f"the highest average payout among traditional UK bookmakers at <b>{bp.pct(top_b['payout'], 2)}</b> "
            f"({bp.pct(top_b['margin'], 2)} margin), compared with <b>{bp.pct(low_b['payout'], 2)}</b> "
            f"({bp.pct(low_b['margin'], 2)} margin) at the highest-margin bookmaker — a gap of <b>{gap:.2f} percentage points</b> "
            f"on the exact same fixtures. Taking the best price across all bookmakers pushes the combined payout even higher."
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
      <p class="muted" style="margin-top:0">Higher payout (lower margin) means better odds on average. "Best-price %" is how often a bookmaker matches or beats every other traditional bookmaker on home, draw or away.</p>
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
      <p><b>Citing this data:</b> journalists, bloggers and podcasters are welcome to quote figures from this page with a link to <code>https://pitchsideodds.com/bookmaker-margins.html</code>. You can also embed live football odds on your own site with our <a href="widget.html">free odds widget</a>.</p>
{RG}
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
    return url
