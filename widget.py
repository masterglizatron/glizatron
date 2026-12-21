"""Free embeddable football odds widget (widget.html + widget-frame.html + data/widget.json).

Built by build_pages.py on every publish. Gives UK football fan sites, blogs, podcasts and
communities a free, zero-API-key live odds table they can embed in one snippet, with a
"Powered by Pitchside Odds" attribution link back to pitchsideodds.com.
"""
import json

RG = """      <div class="callout warn">
        <p style="margin:0"><b>18+ only.</b> This widget displays football odds comparisons and responsible-gambling messaging. Do not embed it on websites aimed at under-18s. Free, confidential help: 0808 8020 133, 24/7. <a href="responsible-gambling.html">More help and tools</a>.</p>
      </div>"""

FOLLOW = ('<p class="follow-x">Get the Bet of the Weekend every Friday and the result every Monday: follow '
          '<a href="https://x.com/Pitchsideodds" target="_blank" rel="noopener me"><b>@Pitchsideodds</b> on X</a> or join us '
          '<a href="https://t.me/pitchsideodds" target="_blank" rel="noopener me">on <b>Telegram</b></a>.</p>')


def build(bp, out_dir, by_league, fetched):
    """Write data/widget.json, widget-frame.html and widget.html. Returns sitemap URL."""
    data_dir = out_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    payload = {
        "updated": bp.when(fetched) + " UK",
        "siteUrl": bp.SITE_URL,
        "leagues": [{"key": l["key"], "name": l["name"], "color": l["color"]} for l, _ in by_league],
        "matches": [],
    }
    for league, items in by_league:
        for a in items:
            bh, bd, ba = a["best"]
            payload["matches"].append({
                "lg": league["key"],
                "lgn": league["name"],
                "c": league["color"],
                "ko": a["ev"]["commence_time"],
                "when": bp.when(a["kickoff"]),
                "h": a["names"][0],
                "a": a["names"][2],
                "s": a["slug"],
                "p": [round(bh["price"], 2), round(bd["price"], 2), round(ba["price"], 2)],
                "b": [bh["books"][0]["title"], bd["books"][0]["title"], ba["books"][0]["title"]],
            })
    payload["matches"].sort(key=lambda m: m["ko"])
    (data_dir / "widget.json").write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # Standalone lightweight iframe page
    frame_html = f"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex">
  <title>Live Football Odds Widget | {bp.esc(bp.SITE_NAME)}</title>
  <style>
    :root,[data-theme="dark"]{{--bg:#111c45;--bg2:#172456;--line:#273a7a;--text:#eef2ff;--muted:#9aa8d6;--acc:#2be3a0}}
    [data-theme="light"]{{--bg:#ffffff;--bg2:#f5f6ff;--line:#dde2f7;--text:#121738;--muted:#5d6690;--acc:#0aa572}}
    *{{box-sizing:border-box}}
    html,body{{margin:0;padding:0;background:var(--bg);color:var(--text);font:13.5px/1.4 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}}
    .wrap{{border:1px solid var(--line);border-radius:12px;overflow:hidden;background:var(--bg)}}
    .hd{{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:10px 12px;background:var(--bg2);border-bottom:1px solid var(--line)}}
    .hd b{{font-size:14px;letter-spacing:-0.01em}}
    .hd small{{color:var(--muted);font-size:11.5px}}
    table{{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}}
    th{{text-align:left;font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted);padding:7px 10px;border-bottom:1px solid var(--line)}}
    th.num,td.num{{text-align:center;width:68px}}
    td{{padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:middle}}
    tr:last-child td{{border-bottom:0}}
    a.m{{color:var(--text);text-decoration:none;font-weight:600;display:block}}
    a.m:hover{{color:var(--acc)}}
    .sub{{font-size:11px;color:var(--muted);display:flex;gap:6px;align-items:center;margin-top:2px}}
    .dot{{width:7px;height:7px;border-radius:50%;display:inline-block;flex:none}}
    .od{{font-weight:700;font-size:14px;display:block}}
    .bk{{font-size:10.5px;color:var(--muted);display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:66px;margin:0 auto}}
    .ft{{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;padding:8px 12px;background:var(--bg2);border-top:1px solid var(--line);font-size:11.5px;color:var(--muted)}}
    .ft a{{color:var(--acc);font-weight:700;text-decoration:none}}
    .ft a:hover{{text-decoration:underline}}
    .empty{{padding:16px 12px;color:var(--muted);text-align:center}}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="hd"><b id="w-title">Football Odds</b><small id="w-upd">Loading…</small></div>
    <div id="w-body"><div class="empty">Loading live UK odds…</div></div>
    <div class="ft">
      <span>18+ Gamble responsibly · 0808 8020 133</span>
      <span>Odds by <a id="w-home" href="{bp.esc(bp.SITE_URL)}" target="_blank" rel="noopener">{bp.esc(bp.SITE_NAME)}</a></span>
    </div>
  </div>
  <script>
  (() => {{
    const q = new URLSearchParams(location.search);
    const lg = q.get("league") || "all";
    const limit = Math.max(1, Math.min(12, parseInt(q.get("limit") || "5", 10) || 5));
    const theme = q.get("theme") === "light" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", theme);
    const esc = s => String(s).replace(/[&<>"']/g, c => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}}[c]));

    fetch("data/widget.json", {{ cache: "no-store" }})
      .then(r => r.json())
      .then(d => {{
        const now = Date.now();
        const lgInfo = d.leagues.find(x => x.key === lg);
        document.getElementById("w-title").textContent = lgInfo ? `${{lgInfo.name}} Best Odds` : "Live Football Best Odds";
        document.getElementById("w-upd").textContent = `Updated ${{d.updated}}`;
        const rows = d.matches
          .filter(m => (lg === "all" || m.lg === lg) && Date.parse(m.ko) > now)
          .slice(0, limit);
        if (!rows.length) {{
          document.getElementById("w-body").innerHTML = '<div class="empty">No upcoming fixtures priced right now.</div>';
          return;
        }}
        const base = d.siteUrl || "{bp.esc(bp.SITE_URL)}";
        const trs = rows.map(m => `
          <tr>
            <td>
              <a class="m" href="${{base}}match/${{esc(m.s)}}.html" target="_blank" rel="noopener">${{esc(m.h)}} v ${{esc(m.a)}}</a>
              <span class="sub"><span class="dot" style="background:${{esc(m.c)}}"></span>${{esc(m.lgn)}} · ${{esc(m.when)}}</span>
            </td>
            <td class="num"><span class="od">${{m.p[0].toFixed(2)}}</span><span class="bk">${{esc(m.b[0])}}</span></td>
            <td class="num"><span class="od">${{m.p[1].toFixed(2)}}</span><span class="bk">${{esc(m.b[1])}}</span></td>
            <td class="num"><span class="od">${{m.p[2].toFixed(2)}}</span><span class="bk">${{esc(m.b[2])}}</span></td>
          </tr>`).join("");
        document.getElementById("w-body").innerHTML = `<table><thead><tr><th>Match (UK time)</th><th class="num">Home</th><th class="num">Draw</th><th class="num">Away</th></tr></thead><tbody>${{trs}}</tbody></table>`;
      }})
      .catch(() => {{
        document.getElementById("w-body").innerHTML = '<div class="empty">Unable to load odds right now.</div>';
      }});
  }})();
  </script>
</body>
</html>
"""
    (out_dir / "widget-frame.html").write_text(frame_html, encoding="utf-8")

    # Public builder / documentation page
    url = f"{bp.SITE_URL}widget.html"
    league_opts = ['<option value="all">All 7 leagues</option>'] + [
        f'<option value="{bp.esc(l["key"])}"{" selected" if l["key"] == "soccer_epl" else ""}>{bp.esc(l["name"])}</option>'
        for l, _ in by_league
    ]
    body = f"""    <p class="crumbs"><a href="./">Home</a> › Free odds widget</p>
    {bp.crumbs_ld([("Home", bp.SITE_URL), ("Free odds widget", url)])}
    <article class="doc">
      <h1>Free embeddable football odds widget</h1>
      <p class="lead">Add live UK football best odds to your fan site, club blog, podcast page or match preview in one paste. Free, no API key, no sign-up, and updated automatically.</p>

      <div class="calc-box" id="wg-app">
        <div class="calc-grid">
          <label>Competition
            <select id="wg-league">{''.join(league_opts)}</select>
          </label>
          <label>Matches to show
            <select id="wg-limit">
              <option value="3">3 matches</option>
              <option value="5" selected>5 matches</option>
              <option value="8">8 matches</option>
              <option value="10">10 matches</option>
            </select>
          </label>
          <label>Theme
            <select id="wg-theme">
              <option value="dark" selected>Dark</option>
              <option value="light">Light</option>
            </select>
          </label>
        </div>

        <h2 style="margin-top:8px">Live preview</h2>
        <iframe id="wg-preview" src="widget-frame.html?league=soccer_epl&amp;limit=5&amp;theme=dark" title="Pitchside Odds live widget preview" style="width:100%;height:390px;border:0;border-radius:12px" loading="lazy"></iframe>

        <h2>Embed code</h2>
        <textarea id="wg-code" readonly rows="4" style="width:100%;font-family:ui-monospace,Consolas,monospace;font-size:12.5px;padding:10px 12px;border-radius:8px;border:1px solid var(--line);background:var(--panel);color:var(--text)"></textarea>
        <div class="calc-actions-inline" style="margin-top:10px">
          <button type="button" class="calc-btn" id="wg-copy">Copy embed code</button>
          <span class="muted" id="wg-msg" style="font-size:12.5px">Works on WordPress, Ghost, Squarespace and plain HTML.</span>
        </div>
      </div>

      <h2>Why embed this widget?</h2>
      <ul>
        <li><b>Always current:</b> shows the highest decimal price across 15+ UK bookmakers and betting exchanges (commission adjusted), refreshed daily and hourly before kick-off.</li>
        <li><b>Zero setup:</b> no API keys, no scripts to maintain, and no third-party tracking cookies.</li>
        <li><b>Clean attribution:</b> please keep the small link back to Pitchside Odds intact so we can keep the widget free.</li>
      </ul>
      <p>Looking for bookmaker payout stats to quote in an article? See our live <a href="bookmaker-margins.html">UK bookmaker margins league table</a>, or explore our <a href="calculators/">free betting calculators</a>.</p>
{RG}
      {FOLLOW}
      <p><a class="go" href="./">Compare live football odds</a></p>
    </article>

    <script>
    (() => {{
      const lg = document.getElementById("wg-league");
      const lim = document.getElementById("wg-limit");
      const th = document.getElementById("wg-theme");
      const frame = document.getElementById("wg-preview");
      const code = document.getElementById("wg-code");
      const copyBtn = document.getElementById("wg-copy");
      const msg = document.getElementById("wg-msg");
      const base = "{bp.esc(bp.SITE_URL)}";

      function update() {{
        const n = parseInt(lim.value, 10) || 5;
        const h = 118 + n * 54;
        const qs = `league=${{encodeURIComponent(lg.value)}}&limit=${{n}}&theme=${{encodeURIComponent(th.value)}}`;
        frame.src = `widget-frame.html?${{qs}}`;
        frame.style.height = h + "px";
        code.value = `<iframe src="${{base}}widget-frame.html?${{qs}}" width="100%" height="${{h}}" style="border:0;border-radius:12px;max-width:680px" loading="lazy" title="Live Football Odds by Pitchside Odds"></iframe>\\n<p style="font-size:12px;margin:4px 0 0">Live UK football odds by <a href="${{base}}" target="_blank" rel="noopener">Pitchside Odds</a> · 18+ Gamble responsibly.</p>`;
      }}
      [lg, lim, th].forEach(el => el.addEventListener("change", update));
      copyBtn.addEventListener("click", () => {{
        if (!navigator.clipboard) return;
        navigator.clipboard.writeText(code.value).then(() => {{
          copyBtn.textContent = "Copied";
          msg.textContent = "Embed snippet copied to clipboard.";
          setTimeout(() => {{ copyBtn.textContent = "Copy embed code"; }}, 1600);
        }}).catch(() => {{}});
      }});
      update();
    }})();
    </script>"""

    desc = "Embed live UK football odds comparison tables on your blog, fan site or podcast page for free. No API key or sign-up required; updated daily and hourly on matchdays."
    (out_dir / "widget.html").write_text(
        bp.page(f"Free embeddable football odds widget | {bp.SITE_NAME}", desc, url, body, ""),
        encoding="utf-8",
    )
    return url
