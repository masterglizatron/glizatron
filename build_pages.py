"""Build a page for every upcoming match, a list of all matches, a sitemap and robots.txt.

The GitHub workflow runs this after each odds update, so match pages are always current.

    python build_pages.py _site      (writes into the _site folder)

Reads config.js and data/*.json. Uses only the Python standard library.
"""
import html
import json
import re
import sys
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:  # Boxing Day / New Year's Day odds pages
    import festive
except Exception:
    festive = None

try:  # weekend best-bets page (best-bets.html)
    import weekend
except Exception:
    weekend = None

try:  # team odds pages (team/*.html)
    import teams
except Exception:
    teams = None

try:  # RSS feed of upcoming matches (feed.xml)
    import feed
except Exception:
    feed = None

try:  # betting guides (guides/*.html)
    import guides
except Exception:
    guides = None

try:  # betting calculators (calculators/*.html)
    import calculators
except Exception:
    calculators = None

try:  # live UK bookmaker margins league table (bookmaker-margins.html)
    import bookmakers
except Exception:
    bookmakers = None

try:  # free embeddable football odds widget (widget.html + widget-frame.html)
    import widget
except Exception:
    widget = None

try:  # optional: per-match share images need Pillow
    import share_images
except Exception:
    share_images = None

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "_site"
UTC = timezone.utc
NOW = datetime.now(UTC)

# ---------------- settings from config.js ----------------
CONFIG = (HERE / "config.js").read_text(encoding="utf-8")


def cfg_str(name, default=""):
    m = re.search(rf'\b{name}:\s*"([^"]*)"', CONFIG)
    return m.group(1) if m else default


def cfg_num(name, default):
    m = re.search(rf'\b{name}:\s*([\d.]+)', CONFIG)
    return float(m.group(1)) if m else default


def cfg_block(name):
    m = re.search(rf'\b{name}:\s*\{{(.*?)\}}', CONFIG, re.S)
    if not m:
        return {}
    return {k: s if n == "" else float(n)
            for k, s, n in re.findall(r'(\w+):\s*(?:"([^"]*)"|([\d.]+))', m.group(1))}


SITE_NAME = cfg_str("siteName", "Pitchside Odds")
SITE_URL = cfg_str("siteUrl").rstrip("/") + "/"
THRESHOLD = cfg_num("valueThreshold", 0.03)
LEAGUES = [dict(key=k, name=n, color=c) for k, n, c in
           re.findall(r'\{\s*key:\s*"([^"]+)",\s*name:\s*"([^"]+)",\s*color:\s*"([^"]+)"', CONFIG)]
COMMISSION = {k: float(v) for k, v in cfg_block("exchangeCommission").items()}
_ex = re.search(r'excludedBookmakers:\s*\[(.*?)\]', CONFIG, re.S)
EXCLUDED = set(re.findall(r'"([^"]+)"', _ex.group(1))) if _ex else set()
BOOK_NAMES = cfg_block("bookmakerNames")
AFFILIATE = {k: v for k, v in cfg_block("affiliateLinks").items() if v}
BOOK_SITES = {k: v for k, v in cfg_block("bookmakerSites").items() if v}

# ---------------- helpers ----------------
esc = html.escape


def slug(text):
    """Must match matchSlug() in app.js."""
    t = unicodedata.normalize("NFD", text)
    t = "".join(c for c in t if not ("\u0300" <= c <= "\u036f")).lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def match_slug(ev):
    return f'{slug(ev["home_team"])}-v-{slug(ev["away_team"])}-{ev["commence_time"][:10]}'


def safe_url(u):
    return u if isinstance(u, str) and re.fullmatch(r"https://[^\s\"<>]+", u) else ""


def parse_time(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def uk_time(dt):
    """UTC to UK clock time (GMT/BST) without needing time-zone data installed."""
    def last_sunday(month):
        d = datetime(dt.year, month, 31, 1, tzinfo=UTC)
        while d.weekday() != 6:
            d -= timedelta(days=1)
        return d
    return dt + timedelta(hours=1) if last_sunday(3) <= dt < last_sunday(10) else dt


def when(dt, year=False):
    d = uk_time(dt)
    return f"{d:%a} {d.day} {d:%b}{' ' + str(d.year) if year else ''}, {d:%H:%M}"


LADDER = []
for f in ("1/100 1/50 1/33 1/25 1/20 1/16 1/14 1/12 1/10 1/9 1/8 2/15 1/7 2/13 1/6 2/11 1/5 2/9 1/4 2/7 3/10 1/3 "
          "4/11 2/5 4/9 1/2 8/15 4/7 8/13 4/6 8/11 4/5 5/6 10/11 1/1 21/20 11/10 6/5 5/4 11/8 6/4 8/5 13/8 7/4 9/5 "
          "15/8 2/1 85/40 9/4 12/5 5/2 13/5 11/4 3/1 16/5 10/3 7/2 4/1 9/2 5/1 11/2 6/1 13/2 7/1 15/2 8/1 17/2 9/1 "
          "10/1 11/1 12/1 14/1 16/1 18/1 20/1 22/1 25/1 28/1 33/1 40/1 50/1 66/1 80/1 100/1 150/1 200/1 250/1 "
          "500/1 1000/1").split():
    n, d = f.split("/")
    LADDER.append((f, int(n) / int(d)))


def frac(p):
    f = min(LADDER, key=lambda x: abs(x[1] - (p - 1)))[0]
    return "Evens" if f == "1/1" else f


def pct(x, dp=1):
    return f"{x * 100:.{dp}f}%"


def a_an(p):
    """'a 70%' but 'an 8%', 'an 11%', 'an 18%', 'an 86%'."""
    digits = p.rstrip("%").split(".")[0]
    return ("an " if digits.startswith("8") or digits in ("11", "18") else "a ") + p


def ex_tag(b):
    return f' <small class="extag" title="Betting exchange: price after {pct(b["commission"], 0)} commission">EX</small>' if b["commission"] else ""


def who(best):
    first = best["books"][0]["title"]
    more = len(best["books"]) - 1
    return first + (f" and {more} other{'s' if more > 1 else ''}" if more else "")


# ---------------- maths (mirrors analyse() in app.js) ----------------
def analyse(ev):
    ev["bookmakers"] = [b for b in ev.get("bookmakers", []) if b.get("key") not in EXCLUDED]
    names = [ev["home_team"], "Draw", ev["away_team"]]
    books = []
    for b in ev.get("bookmakers", []):
        m = next((m for m in b.get("markets", []) if m["key"] == "h2h"), None)
        if not m:
            continue
        outs = [next((o for o in m["outcomes"] if o["name"] == n), None) for n in names]
        if any(o is None or not o.get("price", 0) > 1 for o in outs):
            continue
        c = COMMISSION.get(b["key"], 0)
        prices = [round(1 + (o["price"] - 1) * (1 - c), 3) if c else o["price"] for o in outs]
        books.append(dict(key=b["key"], title=BOOK_NAMES.get(b["key"], b["title"]), prices=prices,
                          raw=[o["price"] for o in outs], commission=c, margin=sum(1 / p for p in prices) - 1,
                          slips=[safe_url(o.get("link")) for o in outs],
                          page=safe_url(m.get("link")) or safe_url(b.get("link")) or BOOK_SITES.get(b["key"], "")))
    if not books:
        return None
    ex_fair = []
    for b in ev.get("bookmakers", []):
        if not COMMISSION.get(b["key"]):
            continue
        back = next((m for m in b.get("markets", []) if m["key"] == "h2h"), None)
        lay = next((m for m in b.get("markets", []) if m["key"] == "h2h_lay"), None)
        if not back or not lay:
            continue
        mids = []
        for n in names:
            bo = next((o for o in back["outcomes"] if o["name"] == n), None)
            lo = next((o for o in lay["outcomes"] if o["name"] == n), None)
            ok = bo and lo and bo["price"] > 1 and lo["price"] >= bo["price"] and lo["price"] / bo["price"] <= 1.25
            mids.append((bo["price"] + lo["price"]) / 2 if ok else None)
        if None in mids:
            continue
        p = [1 / x for x in mids]
        ex_fair.append([x / sum(p) for x in p])
    if ex_fair:
        fair = [sum(f[i] for f in ex_fair) / len(ex_fair) for i in range(3)]
    else:
        fair = [sum(1 / b["prices"][i] / (1 + b["margin"]) for b in books) / len(books) for i in range(3)]
    best = []
    for i in range(3):
        price = max(b["prices"][i] for b in books)
        best.append(dict(price=price, books=[b for b in books if b["prices"][i] == price], fair=fair[i],
                         edge=price * fair[i] - 1))
    return dict(ev=ev, names=names, books=books, best=best, fair_from_exchange=bool(ex_fair),
                kickoff=parse_time(ev["commence_time"]), slug=match_slug(ev),
                payout=1 / sum(1 / b["price"] for b in best),
                avg_payout=sum(1 / (1 + b["margin"]) for b in books) / len(books))


def is_value(a, i):
    return a["best"][i]["edge"] >= THRESHOLD and len(a["books"]) >= 3


# ---------------- page parts ----------------
ICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Ccircle cx='16' cy='16' "
        "r='13' fill='none' stroke='%2334d27b' stroke-width='5'/%3E%3Ccircle cx='16' cy='16' r='4' fill='%2334d27b'/%3E%3C/svg%3E")


def page(title, description, canonical, body, root, image=None):
    return f"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <link rel="canonical" href="{esc(canonical)}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:url" content="{esc(canonical)}">
  <meta property="og:site_name" content="{esc(SITE_NAME)}">
  <meta property="og:image" content="{esc(image or SITE_URL + 'og-image.png')}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="theme-color" content="#0f172a">
  <link rel="icon" href="{ICON}">
  <link rel="apple-touch-icon" href="{root}icon-180.png">
  <link rel="manifest" href="{root}manifest.webmanifest">
  <link rel="alternate" type="application/rss+xml" title="{esc(SITE_NAME)}: upcoming match odds" href="{SITE_URL}feed.xml">
  <link rel="stylesheet" href="{root}styles.css">
  <script src="{root}config.js"></script>
  <script src="{root}site.js"></script>
</head>
<body>
  <div class="age-bar"><b>18+</b> Gamble responsibly. Only bet what you can afford to lose. <a href="{root}responsible-gambling.html">Get help</a><span class="hide-sm"> · National Gambling Helpline 0808 8020 133</span></div>
  <header class="top">
    <div class="topin">
      <a class="brand" href="{root}"><span class="logo" aria-hidden="true"></span><span>{esc(SITE_NAME)}</span></a>
      <nav class="top-links" aria-label="Site">
        <a href="{root}">Odds</a><a href="{root}best-bets.html">Best bets</a><a href="{root}offers.html">Free bets</a><a href="{root}team/">Teams</a><a href="{root}calculators/">Calculators</a><a href="{root}guides/">Guides</a>
        <button class="acct-btn" data-account-btn>Sign in</button>
        <button class="icon-btn" data-theme-toggle aria-label="Switch light or dark mode" title="Light / dark"><svg viewBox="0 0 24 24" width="18" height="18"><path fill="currentColor" d="M12 3a9 9 0 1 0 9 9c0-.5 0-.9-.1-1.4A5.5 5.5 0 0 1 13.4 3.1L12 3Z"/></svg></button>
      </nav>
    </div>
  </header>
  <main class="page">
{body}
  </main>
  <footer>
    <div class="footin">
      <ul class="foot-links">
        <li><a href="{root}">Odds</a></li><li><a href="{root}matches.html">All matches</a></li><li><a href="{root}offers.html">Free bets</a></li><li><a href="{root}how-odds-work.html">How odds work</a></li><li><a href="{root}best-bets.html">Best bets</a></li><li><a href="{root}bookmakers/">Bookmakers</a></li><li><a href="{root}bookmaker-margins.html">Margins</a></li><li><a href="{root}calculators/">Calculators</a></li><li><a href="{root}widget.html">Free widget</a></li><li><a href="{root}guides/">Guides</a></li><li><a href="{root}team/">Teams</a></li><li><a href="{root}about.html">About</a></li>
        <li><a href="{root}responsible-gambling.html">Responsible gambling</a></li><li><a href="{root}privacy.html">Privacy</a></li><li><a href="{root}terms.html">Terms</a></li><li><a href="https://x.com/Pitchsideodds" target="_blank" rel="noopener me">Follow us on X</a></li><li><a href="https://t.me/pitchsideodds" target="_blank" rel="noopener me">Telegram</a></li>
      </ul>
      <p><b>18+ only.</b> We compare prices and do not take bets. Odds change quickly: always check the price on the bookmaker's site before you bet. Some links are affiliate links: we may earn a commission at no cost to you (<a href="{root}about.html#affiliate-disclosure">how we make money</a>). Need help? Call the National Gambling Helpline on 0808 8020 133.</p>
    </div>
  </footer>
</body>
</html>
"""


def preview(a, league):
    home, away = a["names"][0], a["names"][2]
    fh, fd, fa = (b["fair"] for b in a["best"])
    k = uk_time(a["kickoff"])
    the = "" if league["name"] in ("La Liga", "Serie A", "Ligue 1") else "the "
    out = [f"{esc(home)} host {esc(away)} in {the}{esc(league['name'])} on {k:%A} {k.day} {k:%B}, "
           f"with kick-off at {k:%H:%M} UK time."]
    fav, fav_p, other_p = (home, fh, fa) if fh >= fa else (away, fa, fh)
    if fav_p >= 0.5:
        out.append(f"The market makes {esc(fav)} clear favourites, giving them {a_an(pct(fav_p, 0))} chance of winning "
                   f"once bookmakers' margins are removed. The draw is rated at {pct(fd, 0)}.")
    elif fav_p - other_p >= 0.1:
        out.append(f"{esc(fav)} are favourites with {a_an(pct(fav_p, 0))} chance of winning, against {pct(other_p, 0)} "
                   f"for their opponents and {pct(fd, 0)} for the draw.")
    else:
        out.append(f"The market sees this as a close match: {esc(home)} {pct(fh, 0)}, {esc(away)} {pct(fa, 0)} "
                   f"and the draw {pct(fd, 0)}.")
    bh, bd, ba = a["best"]
    out.append(f"The best price for {esc(home)} to win is {bh['price']:.2f} ({frac(bh['price'])}) with {esc(who(bh))}, "
               f"the draw is {bd['price']:.2f} ({frac(bd['price'])}) with {esc(who(bd))}, and {esc(away)} are "
               f"{ba['price']:.2f} ({frac(ba['price'])}) with {esc(who(ba))}.")
    paras = [" ".join(out)]
    values = [i for i in range(3) if is_value(a, i)]
    if values:
        bits = []
        for i in values:
            b = a["best"][i]
            sel = "the draw" if i == 1 else f"{esc(a['names'][i])} to win"
            bits.append(f"{sel} at {b['price']:.2f} with {esc(b['books'][0]['title'])} is {pct(b['edge'])} above our fair price")
        paras.append("Value: " + "; ".join(bits) + ". A value price is one a bookmaker has set too high. It doesn't mean the result is likely.")
    else:
        paras.append("None of the prices are far enough above our fair price to count as value right now.")
    if a["payout"] > 1:
        paras.append(f"Taking the best price on all three results gives a payout of {pct(a['payout'])}, which is a sure bet "
                     f"while the prices last. Sure bets close quickly and can fail if a price changes or a stake is limited.")
    else:
        paras.append(f"Taking the best price on every result gives a payout of {pct(a['payout'])}, compared with an "
                     f"average of {pct(a['avg_payout'])} at a single bookmaker. We compared {len(a['books'])} bookmakers and exchanges.")
    return "\n".join(f"<p>{p}</p>" for p in paras)


def match_page(a, league, fetched, others):
    ev, home, away = a["ev"], a["names"][0], a["names"][2]
    url = f"{SITE_URL}match/{a['slug']}.html"
    labels = [f"{home} win", "Draw", f"{away} win"]
    cards = []
    for i, b in enumerate(a["best"]):
        f = b["books"][0]
        more = f" +{len(b['books']) - 1}" if len(b["books"]) > 1 else ""
        edge = f'<span class="edge">+{pct(b["edge"])}</span>' if is_value(a, i) else ""
        cards.append(f'<div><small>{esc(labels[i])}</small><b>{b["price"]:.2f}</b>'
                     f'<span>{frac(b["price"])} · {esc(f["title"])}{ex_tag(f)}{more}{edge}</span></div>')
    rows = []
    for bk in sorted(a["books"], key=lambda x: x["margin"]):
        cells = []
        for i, p in enumerate(bk["prices"]):
            top = ' class="top"' if p == a["best"][i]["price"] else ""
            tip = f' title="{bk["raw"][i]:.2f} on the exchange, before commission"' if bk["commission"] else ""
            cells.append(f"<td{top}{tip}>{p:.2f}</td>")
        aff = AFFILIATE.get(bk["key"])
        link = aff or bk["page"]
        rel = "sponsored nofollow noopener" if aff else "nofollow noopener"
        bet = f'<a class="go sm" href="{esc(link)}" target="_blank" rel="{rel}">Visit</a>' if link else ""
        bk_label = f'<a href="../bookmakers/{slug(bk["title"])}.html">{esc(bk["title"])}</a>' if bookmakers else esc(bk["title"])
        rows.append(f'<tr><td>{bk_label}{ex_tag(bk)}</td>{"".join(cells)}'
                    f'<td class="muted">{pct(1 / (1 + bk["margin"]))}</td><td>{bet}</td></tr>')
    fair_label = "exchange midpoint" if a["fair_from_exchange"] else "margins removed"
    rows.append(f'<tr class="fair"><td>Fair price ({fair_label})</td>'
                + "".join(f"<td>{1 / b['fair']:.2f}</td>" for b in a["best"]) + "<td>100%</td><td></td></tr>")
    more = "".join(f'<li><a href="{o["slug"]}.html"><span>{esc(o["names"][0])} v {esc(o["names"][2])}</span>'
                   f'<small>{when(o["kickoff"])}</small></a></li>' for o in others[:12])
    bh, bd, ba = a["best"]
    k = uk_time(a["kickoff"])
    title = f"{home} vs {away} odds, kick-off time and best prices | {SITE_NAME}"
    desc = (f"{home} vs {away}: kick-off {when(a['kickoff'], True)} UK time. Best odds from {len(a['books'])} UK bookmakers: "
            f"{home} {bh['price']:.2f}, draw {bd['price']:.2f}, {away} {ba['price']:.2f}.")
    fh, fd, fa = (b["fair"] for b in a["best"])
    fav_i = 0 if fh >= fa else 2
    fav_line = (f"{a['names'][fav_i]} are the favourites: once bookmakers' margins are removed, the market gives them "
                f"{a_an(pct(a['best'][fav_i]['fair'], 0))} chance of winning, against {pct(a['best'][2 - fav_i]['fair'], 0)} "
                f"for {a['names'][2 - fav_i]} and {pct(fd, 0)} for the draw.")
    faq = [
        (f"What time is {home} vs {away}?",
         f"{home} vs {away} kicks off at {k:%H:%M} UK time on {k:%A} {k.day} {k:%B} {k.year}, in the {league['name']}."),
        (f"What are the best odds for {home} vs {away}?",
         f"Right now the best prices are {home} {bh['price']:.2f} ({frac(bh['price'])}) with {who(bh)}, the draw "
         f"{bd['price']:.2f} ({frac(bd['price'])}) with {who(bd)}, and {away} {ba['price']:.2f} ({frac(ba['price'])}) with "
         f"{who(ba)}. Odds were checked {when(fetched)} UK time and change quickly, so check the price before you bet."),
        (f"Who is the favourite in {home} vs {away}?", fav_line),
    ]
    faq_html = "".join(f'<h3 style="margin:14px 0 4px;font-size:16px">{esc(q)}</h3><p style="margin:0">{esc(ans)}</p>'
                       for q, ans in faq)
    ld = [{"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
              {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in faq]},
          {"@context": "https://schema.org", "@type": "SportsEvent", "name": f"{home} vs {away}",
           "description": f"{league['name']} match", "sport": "Football", "startDate": ev["commence_time"],
           "eventStatus": "https://schema.org/EventScheduled", "url": url,
           "homeTeam": {"@type": "SportsTeam", "name": home}, "awayTeam": {"@type": "SportsTeam", "name": away},
           "competitor": [{"@type": "SportsTeam", "name": home}, {"@type": "SportsTeam", "name": away}]}]
    ld_html = "".join('<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False).replace("</", "<\\/")
                      + "</script>" for d in ld)
    body = f"""    <p class="crumbs"><a href="../">Home</a> › <a href="../league/{league_slug(league)}.html">{esc(league['name'])}</a> › {esc(home)} v {esc(away)}</p>
    {crumbs_ld([("Home", SITE_URL), (league['name'], f"{SITE_URL}league/{league_slug(league)}.html"), (f"{home} v {away}", url)])}
    {ld_html}
    <div style="--lc:{esc(league['color'])}">
      <div class="mp-head">
        <div>
          <span class="mp-lg">{esc(league['name'])}</span>
          <h1>{esc(home)} v {esc(away)} odds</h1>
          <div class="mp-meta">Kick-off <time datetime="{esc(ev['commence_time'])}" data-local>{when(a['kickoff'], True)} UK time</time> · {len(a['books'])} bookmakers · odds checked {when(fetched)} UK time</div>
        </div>
        <div class="mp-actions">
          <button class="share-btn" data-share data-title="{esc(home)} v {esc(away)} odds">Share</button>
          <a class="go" href="../">Compare all matches</a>
        </div>
      </div>
      <div class="mp-best">{''.join(cards)}</div>
      <section class="mp-card">
        <h2>Match preview</h2>
        {preview(a, league)}
      </section>
      <section class="mp-card">
        <h2>Odds from every bookmaker</h2>
        <table class="books">
          <thead><tr><th>Bookmaker</th><th>{esc(home)}</th><th>Draw</th><th>{esc(away)}</th><th>Payout</th><th></th></tr></thead>
          <tbody>{''.join(rows)}</tbody>
        </table>
        <p class="muted" style="margin-top:10px">Decimal odds. Exchange prices (EX) are shown after the exchange's commission. Prices change quickly: always check the price on the bookmaker's site before you bet.</p>
      </section>
      <section class="mp-card offers-sec" data-offers-wrap hidden><h2>Sign-up offers</h2><p class="muted" style="margin:0 0 10px">New-customer offers from bookmakers we work with. Check the full terms before you sign up.</p><div class="offers-grid" data-offers="3"></div><p style="margin:10px 0 0"><a href="../offers.html">See all offers</a></p></section>
      {f'<section class="mp-card"><p style="margin:0">Team odds: <a href="../team/{slug(home)}.html">{esc(home)} odds</a> · <a href="../team/{slug(away)}.html">{esc(away)} odds</a> · <a href="../calculators/acca-calculator.html">Acca calculator</a> · <a href="../bookmaker-margins.html">Bookmaker margins</a></p></section>' if teams else ''}
      <section class="mp-card"><h2>{esc(home)} vs {esc(away)}: questions</h2>{faq_html}</section>
      <section class="nl-box" data-newsletter></section>
      {f'<section class="mp-card"><h2>More {esc(league["name"])} odds</h2><ul class="mp-list">{more}</ul></section>' if more else ''}
      <section class="mp-card">
        <p style="margin:0"><b>18+. Please gamble responsibly.</b> Set a budget, never chase losses, and remember that betting isn't a way to make money. Free, confidential help is available 24/7 on 0808 8020 133. <a href="../responsible-gambling.html">More help and tools</a>.</p>
      </section>
    </div>"""
    return page(title, desc, url, body, "../", a.get("og"))


def crumbs_ld(items):
    """BreadcrumbList structured data (Google-supported). items: [(name, absolute url)]."""
    data = {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": u}
                                for i, (n, u) in enumerate(items)]}
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def league_slug(league):
    return slug(league["name"])


def league_page(league, items, fetched):
    name = league["name"]
    rows = []
    for a in items:
        cells = []
        for i, b in enumerate(a["best"]):
            badge = f' <span class="vbadge">+{pct(b["edge"], 0)}</span>' if is_value(a, i) else ""
            cells.append(f'<td><b>{b["price"]:.2f}</b>{badge}<small>{esc(b["books"][0]["title"])}</small></td>')
        rows.append(f'<tr><td class="lt-when">{when(a["kickoff"])}</td>'
                    f'<td class="lt-match"><a href="../match/{a["slug"]}.html">{esc(a["names"][0])} v {esc(a["names"][2])}</a></td>'
                    f'{"".join(cells)}<td class="muted">{pct(a["payout"], 1)}</td></tr>')
    values = sum(1 for a in items for i in range(3) if is_value(a, i))
    others = " · ".join(f'<a href="{league_slug(l)}.html">{esc(l["name"])}</a>' for l in LEAGUES if l is not league)
    names = sorted({n for a in items for n in (a["names"][0], a["names"][2])})
    team_links = (f'<section class="mp-card"><h2>{esc(name)} teams</h2><p style="margin:0">'
                  + " · ".join(f'<a href="../team/{slug(n)}.html">{esc(n)}</a>' for n in names)
                  + "</p></section>") if teams and names else ""
    if items:
        intro = (f"Best prices from {max(len(a['books']) for a in items)} UK bookmakers and exchanges on the next "
                 f"{len(items)} {esc(name)} matches. "
                 + (f"{values} price{'s are' if values != 1 else ' is'} currently above our fair price (marked with a green badge). "
                    if values else "No prices are far enough above our fair price to count as value right now. ")
                 + "Choose a match to compare every bookmaker.")
        table = f"""<section class="mp-card">
        <table class="books league-table">
          <thead><tr><th>Kick-off (UK)</th><th>Match</th><th>Home</th><th>Draw</th><th>Away</th><th>Payout</th></tr></thead>
          <tbody>{''.join(rows)}</tbody>
        </table>
        <p class="muted" style="margin-top:10px">Best decimal odds and the bookmaker offering them. Payout is what you'd get back on average per £100 by taking the best price on every result. Odds checked {when(fetched)} UK time; always check the price with the bookmaker before you bet.</p>
      </section>"""
    else:
        intro = f"There are no {esc(name)} matches with odds right now. New fixtures appear here as soon as bookmakers price them."
        table = ""
    body = f"""    <p class="crumbs"><a href="../">Home</a> › <a href="../matches.html">All matches</a> › {esc(name)}</p>
    {crumbs_ld([("Home", SITE_URL), ("All matches", f"{SITE_URL}matches.html"), (name, f"{SITE_URL}league/{league_slug(league)}.html")])}
    <div style="--lc:{esc(league['color'])}">
      <div class="mp-head"><div><span class="mp-lg">{esc(name)}</span><h1>{esc(name)} odds</h1>
        <div class="mp-meta">{intro}</div></div></div>
      {table}
      {team_links}
      <section class="mp-card"><h2>Other competitions &amp; tools</h2><p style="margin:0">{others}</p><p style="margin:8px 0 0"><a href="../best-bets.html">Best bets</a> · <a href="../bookmaker-margins.html">UK bookmaker margins</a> · <a href="../bookmakers/">Bookmaker reviews</a> · <a href="../calculators/">Free betting calculators</a></p></section>
      <section class="nl-box" data-newsletter></section>
      <section class="mp-card offers-sec" data-offers-wrap hidden><h2>Sign-up offers</h2><p class="muted" style="margin:0 0 10px">New-customer offers from bookmakers we work with. Check the full terms before you sign up.</p><div class="offers-grid" data-offers="3"></div><p style="margin:10px 0 0"><a href="../offers.html">See all offers</a></p></section>
      <section class="mp-card"><p style="margin:0"><b>18+. Please gamble responsibly.</b> Value prices are estimates, not tips. Free, confidential help is available 24/7 on 0808 8020 133. <a href="../responsible-gambling.html">More help and tools</a>.</p></section>
    </div>"""
    desc = (f"{name} fixtures and odds: kick-off times and the best price from UK bookmakers on every result for the next "
            f"{len(items)} matches, plus value bets. Updated daily and hourly before kick-off.") if items else f"Compare {name} odds from UK bookmakers. Updated daily."
    return page(f"{name} odds and fixtures: best prices for every match | {SITE_NAME}", desc,
                f"{SITE_URL}league/{league_slug(league)}.html", body, "../")


def matches_page(by_league, total):
    blocks = []
    for league, items in by_league:
        if not items:
            continue
        lis = "".join(f'<li><a href="match/{a["slug"]}.html"><span>{esc(a["names"][0])} v {esc(a["names"][2])}</span>'
                      f'<small>{when(a["kickoff"])}</small></a></li>' for a in items)
        blocks.append(f'<section class="mp-card lg-block" id="{esc(league["key"])}" style="--lc:{esc(league["color"])}">'
                      f'<h2><a href="league/{league_slug(league)}.html">{esc(league["name"])} odds</a></h2><ul class="mp-list">{lis}</ul></section>')
    body = f"""    <p class="crumbs"><a href="./">Home</a> › All matches</p>
    <div class="mp-head"><div><h1>Football odds for every match</h1>
      <div class="mp-meta">{total} upcoming matches. Choose one to compare every bookmaker's price.</div></div></div>
    {''.join(blocks) or '<section class="mp-card"><p>Odds are being updated. Please check back shortly.</p></section>'}"""
    return page(f"Football odds for every match | {SITE_NAME}",
                f"Compare odds from UK bookmakers on {total} upcoming football matches across "
                + ", ".join(l["name"] for l in LEAGUES) + ".",
                f"{SITE_URL}matches.html", body, "")


# ---------------- build ----------------
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    match_dir = OUT / "match"
    match_dir.mkdir(exist_ok=True)
    for old in match_dir.glob("*.html"):
        old.unlink()
    og_dir = OUT / "og"
    if og_dir.exists():
        for old in og_dir.glob("*.png"):
            old.unlink()
    by_league, sitemap, total, newest = [], [], 0, None
    for league in LEAGUES:
        path = HERE / "data" / f"{league['key']}.json"
        items, fetched = [], NOW
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            fetched = datetime.fromtimestamp(data["fetched"] / 1000, UTC)
            for ev in data["events"]:
                if parse_time(ev["commence_time"]) <= NOW:
                    continue  # started: the saved prices are out of date
                a = analyse(ev)
                if a:
                    items.append(a)
        items.sort(key=lambda a: a["kickoff"])
        seen = set()
        items = [a for a in items if not (a["slug"] in seen or seen.add(a["slug"]))]
        for a in items:
            if share_images:
                try:
                    share_images.draw_match(a, league, when(a["kickoff"]), og_dir / f"{a['slug']}.png")
                    a["og"] = f"{SITE_URL}og/{a['slug']}.png"
                except Exception as e:  # a bad image must never stop the build
                    print("share image skipped:", a["slug"], e)
            others = [o for o in items if o is not a]
            (match_dir / f"{a['slug']}.html").write_text(match_page(a, league, fetched, others), encoding="utf-8")
            sitemap.append((f"{SITE_URL}match/{a['slug']}.html", fetched))
        by_league.append((league, items))
        league_dir = OUT / "league"
        league_dir.mkdir(exist_ok=True)
        (league_dir / f"{league_slug(league)}.html").write_text(league_page(league, items, fetched), encoding="utf-8")
        sitemap.append((f"{SITE_URL}league/{league_slug(league)}.html", fetched))
        total += len(items)
        if items:
            newest = max(newest or fetched, fetched)
    (OUT / "matches.html").write_text(matches_page(by_league, total), encoding="utf-8")
    if feed:
        try:
            print("feed items:", feed.build(sys.modules[__name__], OUT, by_league))
        except Exception as e:  # the feed must never stop the odds update
            print("feed skipped:", e)

    home_card = ""
    today = (newest or NOW).date().isoformat()
    urls = [(SITE_URL, today), (f"{SITE_URL}matches.html", today)]
    if weekend:
        try:
            u, home_card = weekend.build(sys.modules[__name__], OUT, by_league, newest or NOW)
            urls.append((u, today))
        except Exception as e:  # the best-bets page must never stop the odds update
            print("best bets skipped:", e)
    seasonal = ""
    if festive:
        try:
            f_urls, seasonal = festive.build(sys.modules[__name__], OUT, by_league)
            urls.extend((u, today) for u in f_urls)
        except Exception as e:  # never stops the odds update
            print("festive pages skipped:", e)
    urls += [(f"{SITE_URL}{p}", None) for p in ("offers.html", "how-odds-work.html", "about.html", "responsible-gambling.html", "privacy.html", "terms.html")]
    if guides:
        try:
            urls += [(u, None) for u in guides.build(sys.modules[__name__], OUT)]
        except Exception as e:  # a guide problem must never stop the odds update
            print("guides skipped:", e)
    if calculators:
        try:
            urls += [(u, None) for u in calculators.build(sys.modules[__name__], OUT)]
        except Exception as e:  # a calculator problem must never stop the odds update
            print("calculators skipped:", e)
    if bookmakers:
        try:
            urls.extend((u, today) for u in bookmakers.build(sys.modules[__name__], OUT, by_league, newest or NOW))
        except Exception as e:  # never stops the odds update
            print("bookmaker margins skipped:", e)
    if widget:
        try:
            urls.append((widget.build(sys.modules[__name__], OUT, by_league, newest or NOW), today))
        except Exception as e:  # never stops the odds update
            print("widget skipped:", e)
    if teams:
        try:
            urls += teams.build(sys.modules[__name__], OUT, by_league, newest or NOW)
        except Exception as e:  # team pages must never stop the odds update
            print("team pages skipped:", e)
    urls += [(u, d.date().isoformat()) for u, d in sitemap]
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u, d in urls:
        xml.append(f"  <url><loc>{esc(u)}</loc>{f'<lastmod>{d}</lastmod>' if d else ''}</url>")
    xml.append("</urlset>")
    (OUT / "sitemap.xml").write_text("\n".join(xml) + "\n", encoding="utf-8")
    # Static pages use %SITE_URL% for addresses that must be absolute (link previews, 404 page).
    for f in ("index.html", "about.html", "privacy.html", "terms.html", "responsible-gambling.html", "how-odds-work.html", "offers.html", "404.html"):
        p = OUT / f
        if p.exists() and OUT.resolve() != HERE:  # never rewrite the source files themselves
            p.write_text(p.read_text(encoding="utf-8").replace("%SITE_URL%", SITE_URL).replace("<!--BEST_BET-->", home_card).replace("<!--SEASONAL-->", seasonal), encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}sitemap.xml\n", encoding="utf-8")
    manifest = {
        "name": SITE_NAME,
        "short_name": "Pitchside",
        "description": "Compare UK football odds from 15+ bookmakers and betting exchanges. Free, no sign-up.",
        "start_url": "./",
        "scope": "./",
        "display": "standalone",
        "background_color": "#0b1016",
        "theme_color": "#0f172a",
        "icons": [
            {"src": "icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
            {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"},
        ],
    }
    (OUT / "manifest.webmanifest").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Built {total} match pages, matches.html, sitemap.xml and robots.txt in {OUT}")


if __name__ == "__main__":
    main()
