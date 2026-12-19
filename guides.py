"""Betting guides: plain-English explainers built into guides/ by build_pages.py.

Rules for this content (see the vault's AI Rules): accurate maths, no promises of
profit, no "risk-free" or "guaranteed", nothing aimed at under-18s, and every guide
ends with responsible-gambling help. We only compare match result (1X2) prices
today, so guides must not claim we compare other markets.
"""

RG = """      <div class="callout warn">
        <p style="margin:0"><b>Betting should be entertainment, not a way to make money.</b> Set a budget, never chase losses, and take a break if it stops being fun. Free, confidential help: 0808 8020 133, 24/7. <a href="../responsible-gambling.html">More help and tools</a>.</p>
      </div>"""

GUIDES = [
    dict(
        slug="both-teams-to-score",
        title="Both teams to score (BTTS) betting explained",
        short="Both teams to score",
        desc="What a both teams to score (BTTS) bet is, how it settles, how to work out returns, and what to check before you bet.",
        lead="A both teams to score bet, often shortened to BTTS, is about goals rather than the result. You only need to know whether each team will score at least once.",
        body="""
      <h2>How it works</h2>
      <p>There are two sides: <b>Yes</b> wins if both teams score at least one goal; <b>No</b> wins if at least one team fails to score. The result doesn't matter. A 1-1 draw, a 3-2 home win and a 1-4 away win are all "Yes". A 0-0, 2-0 or 0-1 are all "No".</p>
      <table class="ref">
        <thead><tr><th>Final score</th><th>BTTS Yes</th><th>BTTS No</th></tr></thead>
        <tbody>
          <tr><td>1-1</td><td>Wins</td><td>Loses</td></tr>
          <tr><td>3-2</td><td>Wins</td><td>Loses</td></tr>
          <tr><td>2-0</td><td>Loses</td><td>Wins</td></tr>
          <tr><td>0-0</td><td>Loses</td><td>Wins</td></tr>
        </tbody>
      </table>

      <h2>Working out your return</h2>
      <p>£10 on BTTS Yes at 4/5 (1.80) returns £18: £8 profit plus your £10 stake. Our <a href="../how-odds-work.html#converter">odds converter</a> does the sums for any price.</p>

      <h2>Rules to check</h2>
      <ul>
        <li><b>90 minutes only.</b> Most bookmakers settle on normal time plus stoppage time. Extra time and penalties usually don't count.</li>
        <li><b>Own goals count</b> for the team they're credited to.</li>
        <li><b>Combined bets</b> such as "BTTS and home win" pay more because both parts must happen.</li>
      </ul>

      <h2>Things to think about</h2>
      <p>BTTS depends on both attacks and both defences. A team that rarely keeps a clean sheet, or a side missing its main striker, changes the picture. Bookmakers know this too, so the price already reflects the obvious facts. As with any market, the same bet can be priced differently at different bookmakers, so it pays to compare.</p>
      <p>Pitchside Odds currently compares match result prices (home, draw, away). The same idea applies to BTTS: check more than one bookmaker before you bet.</p>
""",
    ),
    dict(
        slug="over-under-goals",
        title="Over/under 2.5 goals betting explained",
        short="Over/under goals",
        desc="How over/under goals bets work, why the lines end in .5, what Asian goal lines like 2.0 and 2.25 mean, and how to work out returns.",
        lead="Over/under bets (also called totals) are about how many goals are scored in the match, by either team. The most popular line is 2.5 goals.",
        body="""
      <h2>How it works</h2>
      <p>The bookmaker sets a line and you choose over or under. With <b>over 2.5 goals</b> you need three or more goals; <b>under 2.5</b> wins with two or fewer. Because nobody scores half a goal, a .5 line can't end level: one side always wins.</p>
      <table class="ref">
        <thead><tr><th>Total goals</th><th>Over 1.5</th><th>Over 2.5</th><th>Over 3.5</th></tr></thead>
        <tbody>
          <tr><td>0 or 1</td><td>Loses</td><td>Loses</td><td>Loses</td></tr>
          <tr><td>2</td><td>Wins</td><td>Loses</td><td>Loses</td></tr>
          <tr><td>3</td><td>Wins</td><td>Wins</td><td>Loses</td></tr>
          <tr><td>4 or more</td><td>Wins</td><td>Wins</td><td>Wins</td></tr>
        </tbody>
      </table>

      <h2>Whole and quarter lines</h2>
      <p>Some bookmakers also offer "Asian" goal lines:</p>
      <ul>
        <li><b>Whole lines (2.0, 3.0):</b> if the total lands exactly on the line, your stake is returned. Over 2.0 wins with three or more, and returns your stake if there are exactly two goals.</li>
        <li><b>Quarter lines (2.25, 2.75):</b> your stake is split in half across the two nearest lines. Over 2.25 is half on over 2.0 and half on over 2.5. With exactly two goals, the 2.0 half is returned and the 2.5 half loses.</li>
      </ul>

      <h2>Example</h2>
      <p>£10 on over 2.5 goals at 10/11 (1.91) returns £19.10 if the match finishes 2-1 or higher. At 1-1 you lose the £10.</p>

      <h2>Rules to check</h2>
      <ul>
        <li>Most totals are settled on 90 minutes plus stoppage time, not extra time.</li>
        <li>If a match is abandoned, rules differ: some bookmakers void the bet, while others settle it if the line has already been passed.</li>
      </ul>
      <p>Pitchside Odds currently compares match result prices. For goal markets, the same rule applies: compare a few bookmakers before you bet.</p>
""",
    ),
    dict(
        slug="accumulators",
        title="Accumulator (acca) bets explained: how the odds and risks add up",
        short="Accumulators",
        desc="How football accumulators work, how the odds multiply, why the chance of winning drops so fast, and what acca insurance and boosts really mean.",
        lead="An accumulator, or acca, joins several bets into one. Every selection must win for the bet to pay. The odds multiply, so the possible return grows quickly, and so does the chance of losing.",
        body="""
      <h2>How the odds multiply</h2>
      <p>Multiply the decimal odds of each selection. Four teams each at 2.00 gives 2.00 × 2.00 × 2.00 × 2.00 = <b>16.00</b>, so £5 returns £80 if all four win. If one loses, the whole bet loses.</p>

      <h2>Why the chance of winning falls so fast</h2>
      <p>If each of those four teams really had a 50% chance, the chance of all four winning is 50% × 50% × 50% × 50% = <b>6.25%</b>, about 1 in 16.</p>
      <table class="ref">
        <thead><tr><th>Selections at 2.00</th><th>Acca odds</th><th>Chance all win (if each is 50%)</th></tr></thead>
        <tbody>
          <tr><td>2</td><td>4.00</td><td>25%</td></tr>
          <tr><td>4</td><td>16.00</td><td>6.25%</td></tr>
          <tr><td>6</td><td>64.00</td><td>1.6%</td></tr>
          <tr><td>8</td><td>256.00</td><td>0.4%</td></tr>
        </tbody>
      </table>

      <h2>The margin adds up too</h2>
      <p>Each price includes the bookmaker's margin (see <a href="../how-odds-work.html">how odds work</a>). In an acca those margins multiply. If each selection pays back about 95% on average, a four-fold pays back roughly 95% × 95% × 95% × 95% ≈ <b>81%</b>. In the long run, more selections usually means a bigger share goes to the bookmaker.</p>

      <h2>Better prices matter more in an acca</h2>
      <p>A small difference on each selection grows when the odds multiply. Four selections at 2.10 instead of 2.00 gives 19.45 instead of 16.00, which is over 20% more for the same picks. You have to place the whole acca with one bookmaker, so compare the full combined price rather than picking the best price for each leg.</p>

      <h2>Acca insurance and boosts</h2>
      <p>Some bookmakers offer to refund your stake as a free bet if one selection lets you down, or add a percentage to your winnings. Read the terms: there's usually a minimum number of selections and minimum odds per selection, and refunds are often free bets rather than cash. These offers are there to encourage bigger accas, which usually suit the bookmaker.</p>
""",
    ),
    dict(
        slug="asian-handicap",
        title="Asian handicap betting explained (with worked examples)",
        short="Asian handicap",
        desc="A clear guide to Asian handicap betting: half, whole and quarter lines, when your stake is returned, and worked examples for -0.5, -1, -0.75 and +0.25.",
        lead="Asian handicap gives one team a head start of goals, so there are only two outcomes to bet on instead of three. Depending on the line, a draw can mean your stake back or half your bet settling.",
        body="""
      <h2>The basic idea</h2>
      <p>The handicap is added to the team's score at full time. Bet on Arsenal <b>-1</b> and one goal is taken off Arsenal's score. Bet on their opponents <b>+1</b> and one goal is added to theirs. Then check who's ahead.</p>

      <h2>Half-goal lines (-0.5, -1.5)</h2>
      <p>These can't end level. <b>-0.5</b> is the same as backing the team to win. <b>+0.5</b> wins if the team wins or draws. <b>-1.5</b> needs a win by two or more goals.</p>

      <h2>Whole lines (0, -1, -2)</h2>
      <p>If the adjusted score is level, your stake is returned (a "push"). <b>0</b> is the same as draw no bet. On <b>-1</b>: win by two or more and you win; win by exactly one and you get your stake back; draw or lose and you lose.</p>

      <h2>Quarter lines (-0.25, -0.75, +0.25)</h2>
      <p>Your stake is split equally across the two nearest lines. <b>-0.75</b> is half on -0.5 and half on -1. <b>+0.25</b> is half on 0 and half on +0.5.</p>
      <table class="ref">
        <thead><tr><th>£10 at 2.00 on…</th><th>Win by 2+</th><th>Win by 1</th><th>Draw</th><th>Lose</th></tr></thead>
        <tbody>
          <tr><td>-0.5</td><td>£20</td><td>£20</td><td>£0</td><td>£0</td></tr>
          <tr><td>-0.75</td><td>£20</td><td>£15</td><td>£0</td><td>£0</td></tr>
          <tr><td>-1</td><td>£20</td><td>£10 (stake back)</td><td>£0</td><td>£0</td></tr>
          <tr><td>0 (draw no bet)</td><td>£20</td><td>£20</td><td>£10 (stake back)</td><td>£0</td></tr>
          <tr><td>-0.25</td><td>£20</td><td>£20</td><td>£5</td><td>£0</td></tr>
        </tbody>
      </table>
      <p>For example, on -0.75 with a one-goal win, the £5 on -0.5 wins (£10 back) and the £5 on -1 is returned (£5 back), so £15 in total.</p>

      <h2>Why people use it</h2>
      <p>With two outcomes instead of three, prices tend to sit near evens, and the bookmaker's margin is often lower than on the match result. It's also a simple way to back a strong favourite at a better price, or an underdog with some cover.</p>
      <p>Pitchside Odds currently compares match result prices. If you bet on handicaps, compare a few bookmakers first: lines and prices vary.</p>
""",
    ),
    dict(
        slug="each-way",
        title="Each-way betting in football explained",
        short="Each-way bets",
        desc="How each-way bets work in football markets such as top scorer and league winner, how place terms work, and a worked example of the returns.",
        lead="An each-way bet is two bets of the same stake: one for your pick to win, and one for it to finish in the top few places. It's common in football outright markets such as the top scorer or league winner.",
        body="""
      <h2>How it works</h2>
      <p>A "£5 each-way" bet costs <b>£10</b>: £5 on the win and £5 on the place. The place part pays a fraction of the win odds, set by the <b>place terms</b>, for example "1/4 odds, top 4".</p>

      <h2>Worked example</h2>
      <p>£5 each-way on a team at 10/1 to win the league, with terms of 1/4 odds for a top-four finish. The place odds are a quarter of 10/1, which is 5/2 (3.50).</p>
      <table class="ref">
        <thead><tr><th>Team finishes</th><th>Win part (£5 at 10/1)</th><th>Place part (£5 at 5/2)</th><th>Total back (£10 staked)</th></tr></thead>
        <tbody>
          <tr><td>1st</td><td>£55</td><td>£17.50</td><td>£72.50</td></tr>
          <tr><td>2nd to 4th</td><td>£0</td><td>£17.50</td><td>£17.50</td></tr>
          <tr><td>5th or lower</td><td>£0</td><td>£0</td><td>£0</td></tr>
        </tbody>
      </table>

      <h2>Things to check</h2>
      <ul>
        <li><b>Place terms vary</b> between bookmakers. Both the fraction (1/2, 1/3, 1/4) and the number of places differ, so compare terms as well as prices.</li>
        <li><b>Dead heats.</b> If players tie for a place, for example joint top scorers, the payout is usually reduced. Check the bookmaker's rules.</li>
        <li><b>Short prices.</b> At short odds, the place part can return less than the total you staked, so you lose money even when your pick places.</li>
      </ul>
      <p>Pitchside Odds currently compares match result prices, not outright markets.</p>
""",
    ),
    dict(
        slug="draw-no-bet",
        title="Draw no bet explained: what it is and how the price is set",
        short="Draw no bet",
        desc="How draw no bet works, why the odds are shorter than the match result price, and how to work out a fair draw no bet price from 1X2 odds.",
        lead="Draw no bet removes the draw: if your team wins you get paid, if they lose you lose, and if it's a draw your stake comes back.",
        body="""
      <h2>How it works</h2>
      <p>Pick a team. If they win, the bet wins. If the match is drawn, your stake is returned. If they lose, the bet loses. It's the same as an Asian handicap of 0 (see <a href="asian-handicap.html">Asian handicap explained</a>).</p>

      <h2>Why the odds are shorter</h2>
      <p>You're covered against the draw, so the price is lower than a plain win bet. You can roughly work out a fair draw no bet price from the match result odds:</p>
      <p style="text-align:center"><b>draw no bet ≈ win odds × (1 − 1 ÷ draw odds)</b></p>
      <p>For example, a home win at 2.00 with the draw at 3.50 gives 2.00 × (1 − 1 ÷ 3.50) = 2.00 × 0.714 ≈ <b>1.43</b>. If a bookmaker offers noticeably less than this, it's cheaper to make the bet yourself: put most of your stake on the win and some on the draw.</p>

      <h2>Make it yourself</h2>
      <p>To copy draw no bet with £10 using the prices above, stake £10 ÷ 3.50 ≈ £2.86 on the draw and £7.14 on the home win.</p>
      <ul>
        <li>Home win: £7.14 × 2.00 = £14.28 back.</li>
        <li>Draw: £2.86 × 3.50 = £10.01 back, which is your stake returned.</li>
        <li>Away win: £0.</li>
      </ul>
      <p>That works out to the same 1.43 price. Using the best home and draw prices from different bookmakers can beat the bookmaker's own draw no bet price, which is where <a href="../">comparing match odds</a> helps.</p>
""",
    ),
]


def build(bp, out_dir):
    """Write guides/*.html into out_dir using build_pages' page template. Returns sitemap URLs."""
    gdir = out_dir / "guides"
    gdir.mkdir(parents=True, exist_ok=True)
    base = f"{bp.SITE_URL}guides/"
    urls = []
    others_all = GUIDES + [dict(slug="../how-odds-work", short="How odds work")]
    for g in GUIDES:
        url = f"{base}{g['slug']}.html"
        related = "".join(f'<li><a href="{o["slug"]}.html">{bp.esc(o["short"])}</a></li>'
                          for o in others_all if o is not g)
        article_ld = bp.json.dumps({
            "@context": "https://schema.org", "@type": "Article", "headline": g["title"],
            "description": g["desc"], "mainEntityOfPage": url,
            "publisher": {"@type": "Organization", "name": bp.SITE_NAME, "url": bp.SITE_URL},
        }, ensure_ascii=False).replace("</", "<\\/")
        body = f"""    <p class="crumbs"><a href="../">Home</a> › <a href="./">Guides</a> › {bp.esc(g["short"])}</p>
    {bp.crumbs_ld([("Home", bp.SITE_URL), ("Guides", base), (g["short"], url)])}
    <script type="application/ld+json">{article_ld}</script>
    <article class="doc">
      <h1>{bp.esc(g["title"])}</h1>
      <p class="lead">{bp.esc(g["lead"])}</p>
{g["body"]}
{RG}
      <h2>More guides</h2>
      <ul>{related}</ul>
      <p><a class="go" href="../">Compare today's odds</a></p>
    </article>"""
        (gdir / f"{g['slug']}.html").write_text(
            bp.page(f"{g['title']} | {bp.SITE_NAME}", g["desc"], url, body, "../"), encoding="utf-8")
        urls.append(url)

    items = "".join(f'<li><a href="{g["slug"]}.html"><b>{bp.esc(g["short"])}</b></a><br><small>{bp.esc(g["desc"])}</small></li>'
                    for g in GUIDES)
    hub = f"""    <p class="crumbs"><a href="../">Home</a> › Guides</p>
    {bp.crumbs_ld([("Home", bp.SITE_URL), ("Guides", base)])}
    <article class="doc">
      <h1>Football betting guides</h1>
      <p class="lead">Plain-English explanations of the most common football bets, with worked examples. Start with <a href="../how-odds-work.html">how betting odds work</a> if you're new to it.</p>
      <ul class="guide-list">
        <li><a href="../how-odds-work.html"><b>How betting odds work</b></a><br><small>Fractional, decimal and American odds, implied probability, margins, and a free odds converter.</small></li>
        {items}
      </ul>
{RG}
    </article>"""
    (gdir / "index.html").write_text(
        bp.page(f"Football betting guides | {bp.SITE_NAME}",
                "Plain-English guides to football betting: odds, both teams to score, over/under goals, accumulators, Asian handicap, each-way and draw no bet.",
                base, hub, "../"), encoding="utf-8")
    return [base] + urls
