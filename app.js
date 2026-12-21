(() => {
  "use strict";
  const CFG = window.ODDS_CONFIG;
  const $ = s => document.querySelector(s);
  const LS = {
    get(k, d) { try { const v = localStorage.getItem("ob_" + k); return v == null ? d : JSON.parse(v); } catch { return d; } },
    set(k, v) { try { localStorage.setItem("ob_" + k, JSON.stringify(v)); } catch {} }
  };
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const sum = a => a.reduce((s, x) => s + x, 0);
  const mean = a => a.length ? sum(a) / a.length : 0;
  const pct = (x, d = 1) => (x * 100).toFixed(d) + "%";
  const signed = x => (x > 0 ? "+" : "") + pct(x);
  const money = x => "£" + x.toFixed(2);
  const LEAGUE_NAME = Object.fromEntries(CFG.leagues.map(l => [l.key, l.name]));
  const LEAGUE_COLOR = Object.fromEntries(CFG.leagues.map(l => [l.key, l.color || "#8a94c8"]));
  const dot = k => `<i class="dot" style="--c:${esc(LEAGUE_COLOR[k] || "#8a94c8")}"></i>`;
  const lgTag = k => `<span class="lg">${dot(k)}${esc(LEAGUE_NAME[k])}</span>`;
  const VIEWS = [["matches", "Matches"], ["value", "Value bets"], ["dropping", "Dropping odds"], ["arbs", "Sure bets"], ["community", "Community"], ["mybets", "My bets"], ["books", "Bookmakers"]];
  const DROP_MIN = 0.05;
  const COMMISSION = CFG.exchangeCommission || {};
  const bookName = (key, title) => (CFG.bookmakerNames || {})[key] || title;
  const exTag = b => b.commission ? `<small class="extag" title="Betting exchange: price shown after ${pct(b.commission, 0)} commission">EX</small>` : "";

  const state = {
    view: "matches",
    league: LS.get("league", "all"),
    day: "all", q: "", sort: "time",
    fmt: LS.get("fmt", "dec"),
    theme: LS.get("theme", "dark"),
    myBooks: LS.get("myBooks", null),       // null = every bookmaker
    favTeams: LS.get("favTeams", []),       // pinned favourite clubs
    myBets: LS.get("myBets", []),           // private local bet tracker
    commBets: LS.get("commBets", []),       // customer-posted community bets
    commDraft: null,                        // prefill when posting from bet slip
    officialPicks: [],                      // Pitchside Odds locked picks from data/picks.json
    slip: LS.get("slip", []),               // [{id, i}]
    slipMode: "single",
    stake: LS.get("stake", 10),
    arbStake: 100,
    slipOpen: false,
    leagues: {}, loading: true, open: new Set()
  };
  if (state.league !== "all" && state.league !== "favs" && !LEAGUE_NAME[state.league]) state.league = "all";
  let ALL = [], BY_ID = new Map(), BOOKS = {};

  // ================= data =================
  async function fetchLeague(key) {
    if (CFG.apiKey) {
      const cached = LS.get("cache_" + key, null);
      if (cached && Date.now() - cached.t < CFG.cacheMinutes * 60e3)
        return { events: withOpens(key, cached.events), source: "live", fetched: cached.t, remaining: cached.remaining };
      const url = `https://api.the-odds-api.com/v4/sports/${key}/odds/?apiKey=${encodeURIComponent(CFG.apiKey)}` +
        `&regions=${CFG.region}&markets=h2h&oddsFormat=decimal`;
      const res = await fetch(url);
      if (!res.ok) {
        let msg = "HTTP " + res.status;
        try { msg = (await res.json()).message || msg; } catch {}
        throw new Error(msg);
      }
      const events = await res.json();
      const remaining = res.headers.get("x-requests-remaining");
      LS.set("cache_" + key, { t: Date.now(), events, remaining });
      return { events: withOpens(key, events), source: "live", fetched: Date.now(), remaining };
    }
    try {
      const res = await fetch(`data/${key}.json`, { cache: "no-store" });
      if (res.ok) { const j = await res.json(); return { events: withOpens(key, j.events), source: "static", fetched: j.fetched }; }
    } catch {}
    // Made-up odds only on your own PC. A public site never shows them.
    if (IS_LOCAL) return { events: window.SAMPLE_ODDS.make(key), source: "sample", fetched: Date.now() };
    return { events: [], source: "pending" };
  }
  const IS_LOCAL = location.protocol === "file:" || ["localhost", "127.0.0.1", "[::1]", ""].includes(location.hostname);

  // Remember the first price we saw for each selection, to show odds movement.
  function withOpens(key, events) {
    const EXCL = new Set(CFG.excludedBookmakers || []);
    for (const ev of events) ev.bookmakers = (ev.bookmakers || []).filter(b => !EXCL.has(b.key));
    const seen = LS.get("open_" + key, {}), next = {};
    for (const ev of events) for (const b of ev.bookmakers || []) for (const m of b.markets || []) for (const o of m.outcomes || []) {
      const k = `${ev.id}|${b.key}|${m.key}|${o.name}`;
      if (o.open_price == null) o.open_price = seen[k] ?? o.price;
      next[k] = o.open_price;
    }
    LS.set("open_" + key, next);
    return events;
  }

  async function load() {
    state.loading = true; render();
    const results = await Promise.allSettled(CFG.leagues.map(l => fetchLeague(l.key)));
    results.forEach((r, i) => {
      state.leagues[CFG.leagues[i].key] = r.status === "fulfilled" ? r.value : { events: [], error: r.reason.message };
    });
    BOOKS = {};
    for (const d of Object.values(state.leagues)) for (const ev of d.events) for (const b of ev.bookmakers || []) BOOKS[b.key] = bookName(b.key, b.title);
    try {
      const pr = await fetch("data/picks.json", { cache: "no-store" });
      if (pr.ok) { const pj = await pr.json(); state.officialPicks = Array.isArray(pj.picks) ? pj.picks : []; }
    } catch {}
    state.loading = false;
    recompute(); render();
  }

  // ================= maths =================
  function analyse(ev, league) {
    const names = [ev.home_team, "Draw", ev.away_team];
    const books = [];
    for (const b of ev.bookmakers || []) {
      if (state.myBooks && !state.myBooks.includes(b.key)) continue;
      const m = (b.markets || []).find(m => m.key === "h2h");
      if (!m) continue;
      const os = names.map(n => m.outcomes.find(o => o.name === n));
      if (os.some(o => !o || !(o.price > 1))) continue;
      // Exchanges take commission from winnings: compare what you'd actually get back.
      const c = COMMISSION[b.key] || 0;
      const adj = p => c ? Math.round((1 + (p - 1) * (1 - c)) * 1000) / 1000 : p;
      const prices = os.map(o => adj(o.price));
      books.push({ key: b.key, title: bookName(b.key, b.title), prices, raw: os.map(o => o.price), commission: c,
        slips: os.map(o => safeUrl(o.link)), page: safeUrl(m.link) || safeUrl(b.link),
        opens: os.map(o => adj(o.open_price || o.price)), margin: sum(prices.map(p => 1 / p)) - 1 });
    }
    if (!books.length) return null;
    // Fair price: where a liquid exchange market exists, use its back/lay midpoint (the sharpest
    // estimate). Otherwise fall back to the bookmakers' average with their margins removed.
    const exFair = [];
    for (const b of ev.bookmakers || []) {
      if (!COMMISSION[b.key]) continue;
      const back = (b.markets || []).find(m => m.key === "h2h"), lay = (b.markets || []).find(m => m.key === "h2h_lay");
      if (!back || !lay) continue;
      const mids = names.map(n => {
        const bo = back.outcomes.find(o => o.name === n), lo = lay.outcomes.find(o => o.name === n);
        return bo && lo && bo.price > 1 && lo.price >= bo.price && lo.price / bo.price <= 1.25 ? (bo.price + lo.price) / 2 : null;
      });
      if (mids.some(x => !x)) continue;
      const p = mids.map(x => 1 / x), s = sum(p);
      exFair.push(p.map(x => x / s));
    }
    const fairFromExchange = exFair.length > 0;
    const fair = fairFromExchange
      ? names.map((_, i) => mean(exFair.map(f => f[i])))
      : names.map((_, i) => mean(books.map(b => 1 / b.prices[i] / (1 + b.margin))));
    const best = names.map((_, i) => {
      const price = Math.max(...books.map(b => b.prices[i]));
      const avg = mean(books.map(b => b.prices[i])), avgOpen = mean(books.map(b => b.opens[i]));
      return { price, books: books.filter(b => b.prices[i] === price), fair: fair[i], edge: price * fair[i] - 1, avg, avgOpen, move: avg / avgOpen - 1 };
    });
    const bestMargin = sum(best.map(b => 1 / b.price)) - 1;
    const a = {
      id: ev.id, ev, league, kickoff: new Date(ev.commence_time), names, books, best, fairFromExchange,
      payout: 1 / (1 + bestMargin), avgPayout: mean(books.map(b => 1 / (1 + b.margin))),
      isArb: books.length >= 2 && bestMargin < 0
    };
    a.isValue = i => books.length >= 3 && best[i].edge >= CFG.valueThreshold;
    a.maxEdge = Math.max(...best.map(b => b.edge));
    return a;
  }

  function recompute() {
    ALL = [];
    const now = Date.now();
    for (const [k, d] of Object.entries(state.leagues)) for (const ev of d.events) {
      // Saved odds are pre-match prices; once a match starts they're out of date, so hide it.
      if (d.source === "static" && new Date(ev.commence_time) <= now) continue;
      const a = analyse(ev, k); if (a) ALL.push(a);
    }
    ALL.sort((x, y) => x.kickoff - y.kickoff);
    BY_ID = new Map(ALL.map(a => [a.id, a]));
  }

  const dayKey = d => { const t = new Date(); t.setHours(0, 0, 0, 0); return Math.round((new Date(d).setHours(0, 0, 0, 0) - t) / 864e5); };
  function inScope(a, ignoreLeague) {
    if (!ignoreLeague && state.league === "favs") {
      if (!state.favTeams.includes(a.ev.home_team) && !state.favTeams.includes(a.ev.away_team)) return false;
    } else if (!ignoreLeague && state.league !== "all" && a.league !== state.league) return false;
    if (state.q && !`${a.ev.home_team} ${a.ev.away_team}`.toLowerCase().includes(state.q.toLowerCase())) return false;
    const k = dayKey(a.kickoff);
    return state.day === "all" || (state.day === "today" && k <= 0) || (state.day === "tomorrow" && k === 1) || (state.day === "week" && k < 7);
  }
  const scoped = () => ALL.filter(a => inScope(a));
  const valueItems = list => list.flatMap(a => [0, 1, 2].filter(i => a.isValue(i)).map(i => ({ a, i }))).sort((x, y) => y.a.best[y.i].edge - x.a.best[x.i].edge);
  const dropItems = list => list.flatMap(a => [0, 1, 2].filter(i => a.best[i].move <= -DROP_MIN).map(i => ({ a, i }))).sort((x, y) => x.a.best[x.i].move - y.a.best[y.i].move);

  // ================= formatting =================
  const LADDER = ("1/100 1/50 1/33 1/25 1/20 1/16 1/14 1/12 1/10 1/9 1/8 2/15 1/7 2/13 1/6 2/11 1/5 2/9 1/4 2/7 3/10 1/3 4/11 2/5 4/9 1/2 8/15 4/7 8/13 4/6 8/11 4/5 5/6 10/11 " +
    "1/1 21/20 11/10 6/5 5/4 11/8 6/4 8/5 13/8 7/4 9/5 15/8 2/1 85/40 9/4 12/5 5/2 13/5 11/4 3/1 16/5 10/3 7/2 4/1 9/2 5/1 11/2 6/1 13/2 7/1 15/2 8/1 17/2 9/1 " +
    "10/1 11/1 12/1 14/1 16/1 18/1 20/1 22/1 25/1 28/1 33/1 40/1 50/1 66/1 80/1 100/1 150/1 200/1 250/1 500/1 1000/1")
    .split(" ").map(f => { const [n, d] = f.split("/").map(Number); return { f, v: n / d }; });
  function frac(p) {
    const x = p - 1;
    const b = LADDER.reduce((a, c) => Math.abs(c.v - x) < Math.abs(a.v - x) ? c : a);
    return b.f === "1/1" ? "Evens" : b.f;
  }
  const odds = p => state.fmt === "frac" ? frac(p) : p.toFixed(2);
  const selName = (a, i) => i === 1 ? "Draw" : a.names[i];
  const fixture = a => `${a.ev.home_team} v ${a.ev.away_team}`;

  const BADGE = { williamhill: "WH", paddypower: "PP", skybet: "SB", betfair_sb_uk: "BF", ladbrokes_uk: "LD", coral: "CO",
    betfred: "FR", betfred_uk: "FR", unibet_uk: "UB", betvictor: "BV", betway: "BW", boylesports: "BY", livescorebet: "LS",
    betano_uk: "BN", sport888: "88", leovegas: "LV", casumo: "CA", grosvenor: "GR", virginbet: "VB",
    betfair_ex_uk: "BX", smarkets: "SM", matchbook: "MB" };
  function bk(key, title) {
    const h = [...key].reduce((s, c) => (s * 31 + c.charCodeAt(0)) % 360, 7);
    const caps = title.replace(/[^A-Z]/g, "");
    const ini = BADGE[key] || (caps.length >= 2 ? caps.slice(0, 2) : title.slice(0, 2));
    return `<span class="bk" style="--h:${h}" title="${esc(title)}">${esc(ini)}</span>`;
  }
  function mv(move) {
    if (move <= -0.02) return `<i class="mv short" title="Shortening: average price down ${pct(-move)} since we first saw it">▼</i>`;
    if (move >= 0.02) return `<i class="mv drift" title="Drifting: average price up ${pct(move)} since we first saw it">▲</i>`;
    return "";
  }
  function kick(d) {
    const t = d.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
    const diff = d - Date.now();
    let rel = "";
    if (diff <= 0) rel = `<span class="live">Live</span>`;
    else if (diff < 6 * 36e5) { const mins = Math.round(diff / 6e4), h = Math.floor(mins / 60), m = mins % 60; rel = `in ${h ? h + "h " : ""}${m}m`; }
    return { t, rel };
  }
  function dayLabel(d) {
    const k = dayKey(d);
    if (k < 0) return "Earlier";
    if (k === 0) return "Today";
    if (k === 1) return "Tomorrow";
    return d.toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long" });
  }
  const shortWhen = d => { const k = dayKey(d); const t = d.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
    return (k === 0 ? "Today" : k === 1 ? "Tomorrow" : d.toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" })) + " " + t; };
  const affiliate = key => (CFG.affiliateLinks || {})[key];
  // Where a Bet button goes: our affiliate link if we have one, else the bookmaker's own bet-slip
  // link for this pick (from the odds feed), else its match page, else its football page.
  function go(book, i, text, cls = "go sm") {
    if (!book) return "";
    const aff = affiliate(book.key);
    const slip = i == null ? "" : (book.slips || [])[i];
    const href = aff || slip || book.page || safeUrl((CFG.bookmakerSites || {})[book.key]);
    if (!href) return "";
    const tip = aff ? `Opens ${book.title}` : slip ? `Opens ${book.title} with this pick in its bet slip` : `Opens ${book.title}: find the match there and add your pick`;
    return `<a class="${cls}" href="${esc(href)}" target="_blank" rel="${aff ? "sponsored " : ""}nofollow noopener" title="${esc(tip)}">${esc(text)}</a>`;
  }
  function safeUrl(u) { return typeof u === "string" && /^https:\/\/[^\s"<>]+$/.test(u) ? u : ""; }
  const betLink = (key, title, cls = "go") => go({ key, title, page: "" }, null, `Go to ${title}`, cls);
  const picked = (id, i) => state.slip.some(s => s.id === id && s.i === i);

  // ================= views =================
  function renderNav() {
    const list = scoped();
    const openBets = state.myBets.filter(b => b.status === "open").length;
    const commCount = state.commBets.length + state.officialPicks.length;
    const counts = { value: valueItems(list).length, dropping: dropItems(list).length, arbs: list.filter(a => a.isArb).length, community: commCount, mybets: openBets };
    $("#views").innerHTML = VIEWS.map(([k, label]) =>
      `<button data-act="view" data-view="${k}" class="${state.view === k ? "on" : ""}">${label}${counts[k] ? `<span class="count">${counts[k]}</span>` : ""}</button>`).join("");
  }

  function renderSide() {
    const base = ALL.filter(a => inScope(a, true));
    const n = k => base.filter(a => k === "all" || a.league === k).length;
    const favCount = base.filter(a => state.favTeams.includes(a.ev.home_team) || state.favTeams.includes(a.ev.away_team)).length;
    const total = Object.keys(BOOKS).length;
    $("#side").innerHTML = `
      <h4>Football</h4>
      <div class="leagues">
        <button data-act="league" data-league="all" class="${state.league === "all" ? "on" : ""}"><span>All competitions</span><small>${n("all")}</small></button>
        ${state.favTeams.length ? `<button data-act="league" data-league="favs" class="${state.league === "favs" ? "on" : ""}"><span>★ My teams</span><small>${favCount}</small></button>` : ""}
        ${CFG.leagues.map(l => `<button data-act="league" data-league="${esc(l.key)}" class="${state.league === l.key ? "on" : ""}">
          <span>${dot(l.key)}${esc(l.name)}</span><small>${state.leagues[l.key]?.error ? "!" : n(l.key)}</small></button>`).join("")}
      </div>
      <h4>My teams</h4>
      <button class="mybooks" data-act="teams-modal">
        <span>${state.favTeams.length ? `${state.favTeams.length} pinned` : "Pin favourite clubs"}</span><span class="edit">Edit</span>
      </button>
      ${state.favTeams.length ? `<div class="fav-chips">${state.favTeams.map(t => `<button class="fav-chip" data-act="toggle-fav" data-team="${esc(t)}" title="Unpin ${esc(t)}">${esc(t)} ×</button>`).join("")}</div>` : `<p class="side-note">Pin clubs to filter their fixtures in one tap.</p>`}
      <h4>My bookmakers</h4>
      <button class="mybooks" data-act="books-modal">
        <span>${state.myBooks ? `${state.myBooks.length} of ${total}` : `All ${total}`} bookmakers</span><span class="edit">Edit</span>
      </button>
      <p class="side-note">Only show prices from bookmakers you have accounts with.</p>
      <h4>Official channels</h4>
      <div class="ch-box">
        <a class="ch-link" href="https://t.me/pitchsideodds" target="_blank" rel="noopener me"><span>Telegram</span><small>t.me/pitchsideodds ↗</small></a>
        <a class="ch-link" href="https://x.com/Pitchsideodds" target="_blank" rel="noopener me"><span>X (Twitter)</span><small>@Pitchsideodds ↗</small></a>
      </div>`;
  }

  function renderBanner() {
    const ds = Object.values(state.leagues);
    const errs = CFG.leagues.filter(l => state.leagues[l.key]?.error);
    let html = "";
    if (ds.some(d => d.source === "sample"))
      html += `<div class="banner warn"><b>Sample data.</b> These prices are made up. Add your API key in <code>config.js</code> to show live odds.</div>`;
    else if (ds.length && !state.loading && ds.every(d => d.source === "pending" || d.error))
      html += `<div class="banner warn"><b>Odds are being updated.</b> Please check back shortly.</div>`;
    else if (ds.length && !state.loading) {
      const t = Math.min(...ds.filter(d => d.fetched).map(d => d.fetched));
      const mins = Math.round((Date.now() - t) / 60e3);
      const ago = mins < 1 ? "just now" : mins < 120 ? mins + " min ago" : Math.round(mins / 60) + " hours ago";
      const rem = ds.map(d => d.remaining).filter(x => x != null);
      html += `<div class="banner">${ds.some(d => d.source === "live") ? "Live odds" : "Odds"} · updated ${ago}${rem.length ? ` · ${Math.min(...rem)} API requests left` : ""}</div>`;
    }
    if (errs.length) html += `<div class="banner err">Couldn't load ${errs.map(l => esc(l.name)).join(", ")}: ${esc(state.leagues[errs[0].key].error)}</div>`;
    $("#banner").innerHTML = html;
  }

  function cell(a, i, label) {
    const b = a.best[i], v = a.isValue(i), first = b.books[0];
    return `<button class="cell${v ? " value" : ""}${picked(a.id, i) ? " picked" : ""}" data-act="pick" data-id="${esc(a.id)}" data-i="${i}"
        aria-pressed="${picked(a.id, i)}" title="Add ${esc(selName(a, i))} at ${odds(b.price)} to bet slip">
      <span class="lbl">${label}</span>
      <span class="price">${odds(b.price)}${mv(b.move)}</span>
      <span class="by">${bk(first.key, first.title)}${exTag(first)}${b.books.length > 1 ? `<small>+${b.books.length - 1}</small>` : ""}</span>
      ${v ? `<span class="badge">+${pct(b.edge)}</span>` : ""}
    </button>`;
  }

  function detail(a) {
    const rows = [...a.books].sort((x, y) => x.margin - y.margin).map(b => `
      <tr><td><span class="bkname">${bk(b.key, b.title)}${esc(b.title)}${exTag(b)}</span></td>
      ${b.prices.map((p, i) => `<td class="${p === a.best[i].price ? "top" : ""}"${b.commission ? ` title="Shows as ${odds(b.raw[i])} on the exchange, before ${pct(b.commission, 0)} commission"` : ""}>${odds(p)}${p !== b.opens[i] ? `<i class="mv ${p < b.opens[i] ? "short" : "drift"}" title="Was ${odds(b.opens[i])}">${p < b.opens[i] ? "▼" : "▲"}</i>` : ""}</td>`).join("")}
      <td class="muted">${pct(1 / (1 + b.margin))}</td>
      <td>${go(b, null, "Visit")}</td></tr>`).join("");
    return `<div class="detail">
      <table class="books">
        <thead><tr><th>Bookmaker</th><th>${esc(a.names[0])}</th><th>Draw</th><th>${esc(a.names[2])}</th><th>Payout</th><th></th></tr></thead>
        <tbody>${rows}
          <tr class="fair"><td>Fair price (${a.fairFromExchange ? "exchange midpoint" : "margins removed"})</td>${a.best.map(b => `<td>${odds(1 / b.fair)}</td>`).join("")}<td>100%</td><td></td></tr>
        </tbody>
      </table>
      <p class="note">Average bookmaker payout ${pct(a.avgPayout)}. Taking the best price on every result lifts it to <b>${pct(a.payout)}</b>.
        ${(state.leagues[a.league] || {}).source === "static" ? ` <a href="match/${matchSlug(a.ev)}.html">Full match page →</a>` : ""}</p>
      <div class="pin-row">
        <button class="fav-pin${state.favTeams.includes(a.ev.home_team) ? " on" : ""}" data-act="toggle-fav" data-team="${esc(a.ev.home_team)}">${state.favTeams.includes(a.ev.home_team) ? "★" : "☆"} ${esc(a.ev.home_team)}</button>
        <button class="fav-pin${state.favTeams.includes(a.ev.away_team) ? " on" : ""}" data-act="toggle-fav" data-team="${esc(a.ev.away_team)}">${state.favTeams.includes(a.ev.away_team) ? "★" : "☆"} ${esc(a.ev.away_team)}</button>
      </div>
    </div>`;
  }
  // Must match slug() in build_pages.py.
  function matchSlug(ev) {
    const s = t => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
    return `${s(ev.home_team)}-v-${s(ev.away_team)}-${ev.commence_time.slice(0, 10)}`;
  }

  function matchRow(a, showLeague) {
    const k = kick(a.kickoff), open = state.open.has(a.id);
    return `<div class="match${open ? " open" : ""}" style="--lc:${esc(LEAGUE_COLOR[a.league])}">
      <div class="row">
        <div class="when"><b>${k.t}</b><small>${k.rel}</small></div>
        <button class="teams" data-act="expand" data-id="${esc(a.id)}" aria-expanded="${open}">
          ${showLeague ? lgTag(a.league) : ""}
          <b>${esc(a.ev.home_team)}</b><b>${esc(a.ev.away_team)}</b>
          <small>${a.books.length} bookmakers · <span class="${a.isArb ? "arbtxt" : ""}">payout ${pct(a.payout)}</span> · <u>${open ? "hide" : "compare all"}</u></small>
        </button>
        ${cell(a, 0, "Home")}${cell(a, 1, "Draw")}${cell(a, 2, "Away")}
      </div>
      ${open ? detail(a) : ""}
    </div>`;
  }

  function viewMatches(list) {
    const showLeague = state.league === "all";
    const vCount = valueItems(list).length, dCount = dropItems(list).length, aCount = list.filter(a => a.isArb).length;
    const strip = `<div class="stats">
      <div><b>${list.length}</b><span>matches</span></div>
      <div><b>${Object.keys(BOOKS).length}</b><span>bookmakers</span></div>
      <button data-act="view" data-view="value"><b>${vCount}</b><span>value prices</span></button>
      <button data-act="view" data-view="dropping"><b>${dCount}</b><span>dropping odds</span></button>
      <button data-act="view" data-view="arbs"><b>${aCount}</b><span>sure bets</span></button>
    </div>`;
    if (!list.length) return strip + empty(ALL.length ? "No matches fit your filters." : "No odds to show yet. Please check back shortly.");
    const head = label => `<div class="head"><span>${label}</span><span>Home</span><span>Draw</span><span>Away</span></div>`;
    if (state.sort !== "time") {
      const sorted = [...list].sort(state.sort === "value" ? (x, y) => y.maxEdge - x.maxEdge : (x, y) => y.payout - x.payout);
      return strip + `<section class="day">${head(state.sort === "value" ? "Best value first" : "Highest payout first")}${sorted.map(a => matchRow(a, showLeague)).join("")}</section>`;
    }
    const groups = new Map();
    for (const a of list) { const k = dayLabel(a.kickoff); if (!groups.has(k)) groups.set(k, []); groups.get(k).push(a); }
    return strip + [...groups].map(([day, items]) =>
      `<section class="day">${head(esc(day))}${items.map(a => matchRow(a, showLeague)).join("")}</section>`).join("");
  }

  function viewValue(list) {
    const items = valueItems(list);
    const intro = `<div class="intro"><h2>Value bets</h2><p>Prices at least ${pct(CFG.valueThreshold)} above the fair price. Where a betting exchange has a busy market, the fair price is the midpoint of its back and lay prices, the sharpest estimate available. Otherwise it's the bookmakers' average with their margins removed.
      A value price is one the bookmaker has set too high, not a tip that it will win. Sorted by size of edge.</p></div>`;
    if (!items.length) return intro + empty("No value prices right now. They come and go as bookmakers move their odds.");
    return intro + `<div class="cards">${items.map(({ a, i }) => {
      const b = a.best[i], f = b.books[0];
      return `<div class="vcard">
        <div class="vtop"><span class="edge">+${pct(b.edge)}</span><span class="meta">${dot(a.league)}${esc(LEAGUE_NAME[a.league])} · ${shortWhen(a.kickoff)}</span></div>
        <div class="vsel">${esc(selName(a, i))}${i === 1 ? "" : " to win"}</div>
        <div class="vmatch">${esc(fixture(a))}</div>
        <div class="vnums">
          <div><small>Best price</small><b class="g">${odds(b.price)}</b><span>${bk(f.key, f.title)}${esc(f.title)}${exTag(f)}</span></div>
          <div><small>Fair price</small><b>${odds(1 / b.fair)}</b><span>${pct(b.fair)} chance</span></div>
          <div><small>Avg price</small><b>${odds(b.avg)}</b><span>${a.books.length} books</span></div>
        </div>
        <div class="vacts"><button class="btn${picked(a.id, i) ? " on" : ""}" data-act="pick" data-id="${esc(a.id)}" data-i="${i}">${picked(a.id, i) ? "✓ In bet slip" : "Add to bet slip"}</button>${go(f, i, `Bet at ${f.title}`, "go")}</div>
      </div>`;
    }).join("")}</div>`;
  }

  function viewDropping(list) {
    const items = dropItems(list);
    const intro = `<div class="intro"><h2>Dropping odds</h2><p>Results whose average price has fallen at least ${pct(DROP_MIN, 0)} since we first saw it, biggest drops first.
      Falling odds mean money is coming in on that result. A bookmaker that hasn't cut its price yet may still be offering more than the rest.</p></div>`;
    if (!items.length) return intro + empty("No big price drops right now.");
    return intro + `<div class="tablewrap"><table class="list">
      <thead><tr><th>Selection</th><th>Kick-off</th><th>Was</th><th>Now</th><th>Drop</th><th>Best price now</th><th></th></tr></thead>
      <tbody>${items.map(({ a, i }) => { const b = a.best[i], f = b.books[0]; return `<tr>
        <td><b>${esc(selName(a, i))}</b><small>${esc(fixture(a))} · ${esc(LEAGUE_NAME[a.league])}</small></td>
        <td class="muted nowrap">${shortWhen(a.kickoff)}</td>
        <td class="muted">${odds(b.avgOpen)}</td>
        <td>${odds(b.avg)}</td>
        <td><span class="drop">▼ ${pct(-b.move)}</span></td>
        <td class="nowrap"><b>${odds(b.price)}</b> ${bk(f.key, f.title)}</td>
        <td><button class="btn sm${picked(a.id, i) ? " on" : ""}" data-act="pick" data-id="${esc(a.id)}" data-i="${i}">${picked(a.id, i) ? "✓" : "+ Slip"}</button></td>
      </tr>`; }).join("")}</tbody></table></div>`;
  }

  function viewArbs(list) {
    const items = list.filter(a => a.isArb).sort((x, y) => y.payout - x.payout);
    const T = state.arbStake;
    const intro = `<div class="intro"><h2>Sure bets</h2><p>Matches where backing every result at its best price, spread across bookmakers, pays more than you stake whatever happens.
      They're rare, they vanish within minutes, and bookmakers often limit accounts that use them. Check every price before betting.</p>
      <label class="inline">Total stake £<input type="number" id="arb-stake" min="1" step="1" value="${T}"></label></div>`;
    if (!items.length) return intro + empty("No sure bets right now.");
    return intro + `<div class="cards">${items.map(a => {
      const S = sum(a.best.map(b => 1 / b.price)), ret = T / S;
      return `<div class="vcard arb">
        <div class="vtop"><span class="edge">+${pct(1 / S - 1, 2)}</span><span class="meta">${dot(a.league)}${esc(LEAGUE_NAME[a.league])} · ${shortWhen(a.kickoff)}</span></div>
        <div class="vsel">${esc(fixture(a))}</div>
        <table class="split"><thead><tr><th>Back</th><th>At</th><th>Odds</th><th>Stake</th></tr></thead><tbody>
          ${a.best.map((b, i) => { const f = b.books[0]; return `<tr><td>${esc(selName(a, i))}</td><td class="nowrap">${bk(f.key, f.title)} ${esc(f.title)}${exTag(f)}</td><td>${odds(b.price)}</td><td><b>${money(T * (1 / b.price) / S)}</b></td></tr>`; }).join("")}
        </tbody></table>
        <p class="note">Whatever the result you get back <b>${money(ret)}</b>, a profit of <b class="g">${money(ret - T)}</b>.</p>
      </div>`;
    }).join("")}</div>`;
  }

  function viewBooks(list) {
    const stats = {};
    for (const a of list) for (const b of a.books) {
      const s = stats[b.key] ||= { key: b.key, title: b.title, n: 0, pay: 0, best: 0 };
      s.n++; s.pay += 1 / (1 + b.margin);
      b.prices.forEach((p, i) => { if (p === a.best[i].price) s.best++; });
    }
    const rows = Object.values(stats).map(s => ({ ...s, pay: s.pay / s.n, bestShare: s.best / (s.n * 3) })).sort((x, y) => y.pay - x.pay);
    const intro = `<div class="intro"><h2>Bookmaker ranking</h2><p>Ranked by average payout on the matches you're viewing: the share of stakes a bookmaker pays back on average.
      Higher payout means better odds overall. "Best price" is how often it has the top price on a result.</p></div>`;
    if (!rows.length) return intro + empty("No bookmakers to rank.");
    const top = rows[0].pay;
    return intro + `<div class="tablewrap"><table class="list">
      <thead><tr><th>#</th><th>Bookmaker</th><th>Payout</th><th>Best price</th><th>Matches</th><th></th></tr></thead>
      <tbody>${rows.map((s, idx) => `<tr>
        <td class="muted">${idx + 1}</td>
        <td><span class="bkname">${bk(s.key, s.title)}<b>${esc(s.title)}</b></span></td>
        <td class="nowrap"><b>${pct(s.pay)}</b><span class="bar"><i style="width:${Math.max(4, 100 - (top - s.pay) * 2000)}%"></i></span></td>
        <td>${pct(s.bestShare, 0)}</td>
        <td class="muted">${s.n}</td>
        <td>${go(s, null, "Visit")}</td>
      </tr>`).join("")}</tbody></table></div>`;
  }

  function viewCommunity() {
    const prof = (window.PO_ACCOUNT && window.PO_ACCOUNT.get()) || null;
    const draft = state.commDraft || {};
    const intro = `<div class="intro"><h2>Community bets</h2><p>Share your match picks or weekend accas with their best UK price and reasoning. 18+ only — opinions and price comparisons, never tips.</p></div>`;
    const composer = `<form class="comm-form" id="comm-post-form">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
        <b>${prof ? `Posting as @${esc(prof.handle)}` : "Post your bet"}</b>
        ${prof ? `<button type="button" class="link" data-act="open-account" style="font-size:12.5px">Edit profile</button>` : `<button type="button" class="link" data-act="open-account" style="font-size:12.5px">Create free account first →</button>`}
      </div>
      <div class="comm-form-grid">
        <input id="cm-sel" value="${esc(draft.sel || "")}" placeholder="Your bet (e.g. Arsenal to win / 4-fold acca)" maxlength="120" required>
        <input id="cm-match" value="${esc(draft.match || "")}" placeholder="Match / matches" maxlength="120">
        <input id="cm-odds" value="${esc(draft.odds || "")}" inputmode="decimal" placeholder="Odds (e.g. 2.50)" required>
        <input id="cm-book" value="${esc(draft.book || "")}" placeholder="Bookmaker (e.g. Coral)" maxlength="40">
      </div>
      <textarea id="cm-reason" placeholder="Why do you like this price? (optional — no 'guaranteed', 'risk-free' or 'lock' claims)" maxlength="320"></textarea>
      <div id="cm-err" class="bad" style="font-size:12.5px"></div>
      <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
        <span class="muted" style="font-size:12px">18+ · Please gamble responsibly. You can also click <b>Post to Community</b> in your bet slip.</span>
        <button type="submit" class="btn">Post bet</button>
      </div>
    </form>`;

    const officialCards = [...state.officialPicks].reverse().map(p => {
      const resBadge = p.result ? ` · ${p.result.toUpperCase()}${p.score ? " " + p.score : ""}` : " · Live pick";
      return `<article class="comm-card official">
        <div class="comm-top">
          <div class="comm-user"><span class="comm-av">PO</span><div><b>Pitchside Odds</b> <span class="muted">@Pitchsideodds</span> <span class="comm-badge">Official Bet of the Weekend${esc(resBadge)}</span></div></div>
          <span class="muted" style="font-size:12px">${esc((p.locked || "").slice(0, 10))}</span>
        </div>
        <div class="comm-pick">
          <div><b>${esc(p.selection)}</b><div class="muted" style="font-size:12.5px">${esc(p.home)} v ${esc(p.away)} · ${esc(p.league)}</div></div>
          <div style="text-align:right"><span class="comm-odds">${odds(p.price)}</span><div class="muted" style="font-size:12px">${esc(p.book)}</div></div>
        </div>
        <p class="comm-reason">Picked strictly by the numbers (${p.books} UK bookmakers compared; market implied chance ~${Math.round(p.fair * 100)}%). Every official pick stays on our <a href="best-bets.html#record">public track record</a>.</p>
        <div class="comm-foot"><span>18+ · Price estimate, not a tip</span><div class="comm-acts"><a class="comm-btn" href="best-bets.html" style="text-decoration:none">Track record →</a></div></div>
      </article>`;
    });

    const userCards = state.commBets.map(c => {
      const shareTxt = encodeURIComponent(`${c.sel} at ${c.odds.toFixed(2)}${c.book ? " (" + c.book + ")" : ""}${c.reason ? " — " + c.reason : ""} via @Pitchsideodds https://pitchsideodds.com/ 18+ Gamble responsibly`);
      return `<article class="comm-card">
        <div class="comm-top">
          <div class="comm-user"><span class="comm-av">${esc((c.name || c.handle || "U")[0])}</span><div><b>${esc(c.name || c.handle)}</b> <span class="muted">@${esc(c.handle || "member")}</span></div></div>
          <span class="muted" style="font-size:12px">${esc(c.date || "")}</span>
        </div>
        <div class="comm-pick">
          <div><b>${esc(c.sel)}</b>${c.match ? `<div class="muted" style="font-size:12.5px">${esc(c.match)}</div>` : ""}</div>
          <div style="text-align:right"><span class="comm-odds">${odds(c.odds)}</span>${c.book ? `<div class="muted" style="font-size:12px">${esc(c.book)}</div>` : ""}</div>
        </div>
        ${c.reason ? `<p class="comm-reason">${esc(c.reason)}</p>` : ""}
        <div class="comm-foot">
          <span>18+ · Community member pick</span>
          <div class="comm-acts">
            <button type="button" class="comm-btn${c.liked ? " on" : ""}" data-act="comm-like" data-cid="${esc(c.id)}">👍 Backed (${c.likes || 1})</button>
            <a class="comm-btn" href="https://x.com/intent/tweet?text=${shareTxt}" target="_blank" rel="noopener" style="text-decoration:none">Share to X</a>
            <button type="button" class="comm-btn" data-act="comm-del" data-cid="${esc(c.id)}">Delete</button>
          </div>
        </div>
      </article>`;
    });

    const allCards = [...userCards, ...officialCards].join("");
    return intro + composer + (allCards ? `<div class="comm-list">${allCards}</div>` : empty("No community bets posted yet — share the first pick above."));
  }

  function viewMyBets() {
    const bets = state.myBets;
    let staked = 0, settledPnl = 0, won = 0, lost = 0, openN = 0;
    for (const b of bets) {
      staked += b.stake;
      if (b.status === "won") { won++; settledPnl += b.stake * (b.odds - 1); }
      else if (b.status === "lost") { lost++; settledPnl -= b.stake; }
      else if (b.status === "open") { openN++; }
    }
    const pnlTxt = (settledPnl > 0.004 ? "+" : settledPnl < -0.004 ? "-" : "") + money(Math.abs(settledPnl));
    const pnlCls = settledPnl > 0.004 ? "good" : settledPnl < -0.004 ? "bad" : "";
    const intro = `<div class="intro"><h2>My bets (private browser tracker)</h2><p>Track your own bets privately in this browser — nothing is sent to a server. Log picks straight from the bet slip with <b>Save to My bets</b>, or add one below.</p></div>`;
    const kpis = `<div class="stats mybets-stats">
      <div><b>${money(staked)}</b><span>total staked</span></div>
      <div><b class="${pnlCls}">${pnlTxt}</b><span>settled P&amp;L</span></div>
      <div><b>${won}–${lost}</b><span>won – lost</span></div>
      <div><b>${openN}</b><span>open bets</span></div>
    </div>`;
    const form = `<form class="bet-form" id="bet-add-form">
      <input id="mb-sel" placeholder="Selection (e.g. Arsenal to win)" required>
      <input id="mb-book" placeholder="Bookmaker (e.g. Betfred)">
      <input id="mb-odds" inputmode="decimal" placeholder="Odds (e.g. 2.40)" required>
      <input id="mb-stake" inputmode="decimal" placeholder="Stake (£)" value="${esc(state.stake)}" required>
      <button type="submit" class="btn">Add bet</button>
    </form>`;
    if (!bets.length) return intro + kpis + form + empty("No bets saved yet. Add a bet above or click <b>Save to My bets</b> in the bet slip.");
    const rows = bets.map(b => {
      const ret = b.status === "won" ? b.stake * b.odds : b.status === "void" ? b.stake : b.status === "lost" ? 0 : b.stake * b.odds;
      const prof = b.status === "won" ? b.stake * (b.odds - 1) : b.status === "lost" ? -b.stake : 0;
      return `<tr>
        <td><b>${esc(b.sel)}</b>${b.match ? `<br><small class="muted">${esc(b.match)}</small>` : ""}<br><small class="muted">${esc(b.date || "")}${b.book ? " · " + esc(b.book) : ""}</small></td>
        <td class="nowrap"><b>${odds(b.odds)}</b></td>
        <td class="nowrap">${money(b.stake)}</td>
        <td class="nowrap ${b.status === "won" ? "good" : b.status === "lost" ? "bad" : "muted"}">${b.status === "open" ? "Pot. " + money(ret) : b.status === "void" ? "Void" : (prof >= 0 ? "+" : "-") + money(Math.abs(prof))}</td>
        <td>
          <div class="mb-acts">
            ${["open", "won", "lost", "void"].map(st => `<button type="button" class="mb-st${b.status === st ? " on " + st : ""}" data-act="bet-status" data-bid="${esc(b.id)}" data-st="${st}">${st[0].toUpperCase() + st.slice(1)}</button>`).join("")}
            <button type="button" class="x" data-act="bet-del" data-bid="${esc(b.id)}" aria-label="Delete bet">×</button>
          </div>
        </td>
      </tr>`;
    }).join("");
    return intro + kpis + form + `<div class="tablewrap"><table class="list">
      <thead><tr><th>Bet</th><th>Odds</th><th>Stake</th><th>Result</th><th>Status</th></tr></thead>
      <tbody>${rows}</tbody></table></div>
      <p class="note" style="margin-top:10px">18+ · Tracking your real profit and loss helps keep betting within a budget. <button class="link" data-act="bet-clear-settled">Clear settled bets</button></p>`;
  }

  const empty = msg => `<div class="empty">${msg}</div>`;

  function renderContent() {
    if (state.loading && state.view !== "mybets" && state.view !== "community") { $("#content").innerHTML = `<div class="skeleton">${"<div></div>".repeat(6)}</div>`; return; }
    const list = scoped();
    const v = { matches: viewMatches, value: viewValue, dropping: viewDropping, arbs: viewArbs, community: viewCommunity, mybets: viewMyBets, books: viewBooks }[state.view];
    $("#content").innerHTML = v(list);
    $("#sort-wrap").style.display = state.view === "matches" ? "" : "none";
  }

  // ================= bet slip =================
  function slipSels() { return state.slip.map(s => ({ ...s, a: BY_ID.get(s.id) })); }

  function slipCalc() {
    const sels = slipSels().filter(s => s.a);
    if (!sels.length) return "";
    const st = +state.stake || 0;
    if (state.slipMode === "single" || sels.length < 2) {
      const ret = sum(sels.map(s => st * s.a.best[s.i].price));
      return `<div class="sum"><span>Total stake</span><b>${money(st * sels.length)}</b></div>
        <div class="sum big"><span>Potential returns</span><b>${money(ret)}</b></div>
        <p class="note">Each pick at its best price. Tap <b>Bet</b> to open that bookmaker; we don't place bets, so check the price there before you confirm.</p>`;
    }
    // Accumulator: must be placed with one bookmaker, so compare bookmakers that price every pick.
    // Betting exchanges are left out: they don't offer accumulators on these markets.
    const keys = sels[0].a.books.filter(b => !b.commission).map(b => b.key)
      .filter(k => sels.every(s => s.a.books.some(b => b.key === k)));
    const combos = keys.map(k => ({ key: k, title: BOOKS[k], price: sels.reduce((p, s) => p * s.a.books.find(b => b.key === k).prices[s.i], 1) }))
      .sort((x, y) => y.price - x.price);
    if (!combos.length) return `<p class="note">No single bookmaker prices all of these picks. Remove one to build an accumulator.</p>`;
    const best = combos[0], worst = combos[combos.length - 1];
    return `<div class="sum"><span>Best acca odds</span><b>${odds(best.price)}</b></div>
      <div class="sum"><span>With</span><b class="bkname">${bk(best.key, best.title)}${esc(best.title)}</b></div>
      <div class="sum big"><span>Potential returns</span><b>${money(st * best.price)}</b></div>
      ${combos.length > 1 ? `<p class="note">That's ${money(st * (best.price - worst.price))} more than the worst bookmaker (${esc(worst.title)}).</p>` : ""}
      <details class="grid"><summary>Compare ${combos.length} bookmakers</summary>
        ${combos.map(c => `<div class="sum"><span class="bkname">${bk(c.key, c.title)}${esc(c.title)}</span><b>${odds(c.price)}</b></div>`).join("")}
      </details>
      ${betLink(best.key, best.title, "go block")}`;
  }

  function renderSlip() {
    const sels = slipSels();
    const n = sels.length;
    const ret = (() => { const t = slipCalc().match(/Potential returns<\/span><b>([^<]+)/); return t ? t[1] : ""; })();
    $("#slip").className = "slip" + (state.slipOpen ? " open" : "") + (n ? " has" : "");
    $("#slip").innerHTML = `
      <button class="slip-bar" data-act="slip-toggle"><span>Bet slip <span class="count">${n}</span></span><span>${ret ? "Returns " + ret : ""} <span class="chev">${state.slipOpen ? "▾" : "▴"}</span></span></button>
      <div class="slip-body">
        <div class="slip-head"><h3>Bet slip ${n ? `<span class="count">${n}</span>` : ""}</h3>${n ? `<button class="link" data-act="slip-clear">Clear all</button>` : ""}</div>
        ${!n ? `<div class="slip-empty"><p><b>Your bet slip is empty.</b></p><p>Click any price to add it. We'll find the best bookmaker for each pick, and for accumulators we'll compare the whole bet across bookmakers.</p></div>` : `
        <div class="modes"><button data-act="slip-mode" data-mode="single" class="${state.slipMode === "single" || n < 2 ? "on" : ""}">Singles</button><button data-act="slip-mode" data-mode="acca" class="${state.slipMode === "acca" && n >= 2 ? "on" : ""}" ${n < 2 ? "disabled" : ""}>Accumulator</button></div>
        <div class="sels">${sels.map(s => {
          if (!s.a) return `<div class="sel gone"><span>This match is no longer available.</span><button class="x" data-act="unpick" data-id="${esc(s.id)}" data-i="${s.i}" aria-label="Remove">×</button></div>`;
          const b = s.a.best[s.i], f = b.books[0];
          return `<div class="sel">
            <div><b>${esc(selName(s.a, s.i))}</b><small>${esc(fixture(s.a))}</small><small>${shortWhen(s.a.kickoff)}</small></div>
            <div class="selp"><b>${odds(b.price)}</b><span class="bkname">${bk(f.key, f.title)}${esc(f.title)}${exTag(f)}</span>${go(f, s.i, "Bet")}</div>
            <button class="x" data-act="unpick" data-id="${esc(s.id)}" data-i="${s.i}" aria-label="Remove">×</button>
          </div>`;
        }).join("")}</div>
        <label class="stake">Stake ${state.slipMode === "acca" && n >= 2 ? "" : "per bet"} <span>£<input type="number" id="slip-stake" min="0" step="1" value="${esc(state.stake)}"></span></label>
        <div id="slip-calc">${slipCalc()}</div>
        <div class="slip-acts">
          <button class="btn-save-bet" data-act="log-slip">Save to My bets</button>
          <button class="btn-save-bet" data-act="share-slip-comm">Post to Community</button>
        </div>`}
        <p class="slip-foot">18+ · Please gamble responsibly</p>
      </div>`;
  }

  function togglePick(id, i) {
    const at = state.slip.findIndex(s => s.id === id);
    if (at >= 0 && state.slip[at].i === i) state.slip.splice(at, 1);
    else if (at >= 0) state.slip[at].i = i;           // one result per match
    else state.slip.push({ id, i });
    LS.set("slip", state.slip);
  }

  // ================= bookmaker modal =================
  function openBooksModal() {
    const all = Object.entries(BOOKS).sort((a, b) => a[1].localeCompare(b[1]));
    const sel = new Set(state.myBooks || all.map(([k]) => k));
    $("#modal").hidden = false;
    $("#modal").innerHTML = `<div class="sheet" role="dialog" aria-modal="true" aria-labelledby="mb-title">
      <div class="sheet-head"><h3 id="mb-title">My bookmakers</h3><button class="x" data-act="modal-close" aria-label="Close">×</button></div>
      <p class="note">Pick the bookmakers you have accounts with. Best prices, value bets and sure bets will only use these.</p>
      <div class="bk-actions"><button class="link" data-act="modal-all">Select all</button><button class="link" data-act="modal-none">Clear</button></div>
      <div class="bk-grid">${all.map(([k, t]) => `<label><input type="checkbox" value="${esc(k)}" ${sel.has(k) ? "checked" : ""}>${bk(k, t)}<span>${esc(t)}</span></label>`).join("")}</div>
      <div class="sheet-foot"><button class="btn" data-act="modal-save">Save</button></div>
    </div>`;
    $("#modal .sheet input")?.focus();
  }
  function openTeamsModal() {
    const teams = [...new Set(ALL.flatMap(a => [a.ev.home_team, a.ev.away_team]))].sort((a, b) => a.localeCompare(b));
    const sel = new Set(state.favTeams);
    $("#modal").hidden = false;
    $("#modal").innerHTML = `<div class="sheet" role="dialog" aria-modal="true" aria-labelledby="tm-title">
      <div class="sheet-head"><h3 id="tm-title">My favourite teams</h3><button class="x" data-act="modal-close" aria-label="Close">×</button></div>
      <p class="note">Pin clubs you follow to filter their matches in one click.</p>
      <div class="bk-actions"><button class="link" data-act="modal-none">Clear all</button></div>
      <div class="bk-grid">${teams.map(t => `<label><input type="checkbox" value="${esc(t)}" ${sel.has(t) ? "checked" : ""}><span>${esc(t)}</span></label>`).join("")}</div>
      <div class="sheet-foot"><button class="btn" data-act="teams-save">Save</button></div>
    </div>`;
    $("#modal .sheet input")?.focus();
  }
  function logSlipToMyBets() {
    const sels = slipSels().filter(s => s.a);
    const st = Math.max(0.01, +state.stake || 0);
    if (!sels.length || !st) return;
    const today = new Date().toLocaleDateString("en-GB", { day: "numeric", month: "short" });
    if (state.slipMode === "acca" && sels.length >= 2) {
      const keys = sels[0].a.books.filter(b => !b.commission).map(b => b.key)
        .filter(k => sels.every(s => s.a.books.some(b => b.key === k)));
      const combos = keys.map(k => ({ title: BOOKS[k], price: sels.reduce((p, s) => p * s.a.books.find(b => b.key === k).prices[s.i], 1) }))
        .sort((x, y) => y.price - x.price);
      if (!combos.length) return;
      state.myBets.unshift({
        id: "b_" + Date.now() + "_" + Math.random().toString(36).slice(2, 6),
        sel: `${sels.length}-fold acca: ${sels.map(s => selName(s.a, s.i)).join(" + ")}`,
        match: sels.map(s => fixture(s.a)).join(" · "),
        book: combos[0].title, odds: +combos[0].price.toFixed(2), stake: st, status: "open", date: today
      });
    } else {
      for (const s of sels) {
        const b = s.a.best[s.i];
        state.myBets.unshift({
          id: "b_" + Date.now() + "_" + Math.random().toString(36).slice(2, 6),
          sel: selName(s.a, s.i), match: fixture(s.a),
          book: b.books[0].title, odds: +b.price.toFixed(2), stake: st, status: "open", date: today
        });
      }
    }
    LS.set("myBets", state.myBets);
    state.view = "mybets";
  }
  function prefillCommunityFromSlip() {
    const sels = slipSels().filter(s => s.a);
    if (!sels.length) return;
    if (state.slipMode === "acca" && sels.length >= 2) {
      const keys = sels[0].a.books.filter(b => !b.commission).map(b => b.key)
        .filter(k => sels.every(s => s.a.books.some(b => b.key === k)));
      const combos = keys.map(k => ({ title: BOOKS[k], price: sels.reduce((p, s) => p * s.a.books.find(b => b.key === k).prices[s.i], 1) }))
        .sort((x, y) => y.price - x.price);
      if (combos.length) {
        state.commDraft = {
          sel: `${sels.length}-fold acca: ${sels.map(s => selName(s.a, s.i)).join(" + ")}`,
          match: sels.map(s => fixture(s.a)).join(" · "),
          odds: combos[0].price.toFixed(2),
          book: combos[0].title
        };
      }
    } else {
      const s = sels[0], b = s.a.best[s.i];
      state.commDraft = { sel: selName(s.a, s.i), match: fixture(s.a), odds: b.price.toFixed(2), book: b.books[0].title };
    }
    state.view = "community";
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
  function closeModal() { $("#modal").hidden = true; $("#modal").innerHTML = ""; }

  // ================= render =================
  function render() {
    document.documentElement.dataset.theme = state.theme;
    document.querySelectorAll("#fmt button").forEach(b => b.classList.toggle("on", b.dataset.fmt === state.fmt));
    document.querySelectorAll("#days button").forEach(b => b.classList.toggle("on", b.dataset.day === state.day));
    $("#explain").style.display = state.view === "matches" ? "" : "none";
    renderNav(); renderSide(); renderBanner(); renderContent(); renderSlip();
  }

  // ================= events =================
  document.addEventListener("click", e => {
    const el = e.target.closest("[data-act]");
    if (!el) { if (e.target.id === "modal") closeModal(); return; }
    const d = el.dataset;
    switch (d.act) {
      case "view": state.view = d.view; window.scrollTo({ top: 0, behavior: "smooth" }); break;
      case "league": state.league = d.league; LS.set("league", d.league); break;
      case "day": state.day = d.day; break;
      case "fmt": state.fmt = d.fmt; LS.set("fmt", d.fmt); break;
      case "theme": state.theme = state.theme === "dark" ? "light" : "dark"; LS.set("theme", state.theme); break;
      case "expand": state.open.has(d.id) ? state.open.delete(d.id) : state.open.add(d.id); break;
      case "pick": case "unpick": togglePick(d.id, +d.i); break;
      case "slip-clear": state.slip = []; LS.set("slip", []); break;
      case "slip-mode": state.slipMode = d.mode; break;
      case "slip-toggle": state.slipOpen = !state.slipOpen; break;
      case "books-modal": openBooksModal(); return;
      case "teams-modal": openTeamsModal(); return;
      case "toggle-fav": {
        const t = d.team;
        const idx = state.favTeams.indexOf(t);
        if (idx >= 0) state.favTeams.splice(idx, 1); else state.favTeams.push(t);
        state.favTeams.sort((a, b) => a.localeCompare(b));
        if (!state.favTeams.length && state.league === "favs") state.league = "all";
        LS.set("favTeams", state.favTeams);
        break;
      }
      case "teams-save": {
        state.favTeams = [...document.querySelectorAll("#modal input:checked")].map(c => c.value).sort((a, b) => a.localeCompare(b));
        if (!state.favTeams.length && state.league === "favs") state.league = "all";
        LS.set("favTeams", state.favTeams);
        closeModal(); break;
      }
      case "log-slip": logSlipToMyBets(); break;
      case "share-slip-comm": prefillCommunityFromSlip(); break;
      case "open-account": if (window.PO_ACCOUNT) window.PO_ACCOUNT.open(); return;
      case "comm-like": {
        const c = state.commBets.find(x => x.id === d.cid);
        if (c) { c.liked = !c.liked; c.likes = (c.likes || 1) + (c.liked ? 1 : -1); LS.set("commBets", state.commBets); }
        break;
      }
      case "comm-del": {
        state.commBets = state.commBets.filter(x => x.id !== d.cid);
        LS.set("commBets", state.commBets);
        break;
      }
      case "bet-status": {
        const b = state.myBets.find(x => x.id === d.bid);
        if (b) { b.status = d.st; LS.set("myBets", state.myBets); }
        break;
      }
      case "bet-del": {
        state.myBets = state.myBets.filter(x => x.id !== d.bid);
        LS.set("myBets", state.myBets);
        break;
      }
      case "bet-clear-settled": {
        state.myBets = state.myBets.filter(x => x.status === "open");
        LS.set("myBets", state.myBets);
        break;
      }
      case "modal-close": closeModal(); return;
      case "modal-all": case "modal-none":
        document.querySelectorAll("#modal input[type=checkbox]").forEach(c => c.checked = d.act === "modal-all"); return;
      case "modal-save": {
        const on = [...document.querySelectorAll("#modal input:checked")].map(c => c.value);
        if (!on.length) { alert("Pick at least one bookmaker."); return; }
        state.myBooks = on.length === Object.keys(BOOKS).length ? null : on;
        LS.set("myBooks", state.myBooks);
        closeModal(); recompute(); break;
      }
      default: return;
    }
    render();
  });
  document.addEventListener("keydown", e => { if (e.key === "Escape" && !$("#modal").hidden) closeModal(); });
  $("#search").addEventListener("input", e => { state.q = e.target.value; renderNav(); renderSide(); renderContent(); });
  $("#sort").addEventListener("change", e => { state.sort = e.target.value; renderContent(); });
  document.addEventListener("input", e => {
    if (e.target.id === "slip-stake") {
      state.stake = Math.max(0, +e.target.value || 0); LS.set("stake", state.stake);
      $("#slip-calc").innerHTML = slipCalc();
      const m = slipCalc().match(/Potential returns<\/span><b>([^<]+)/);
      const bar = document.querySelector(".slip-bar > span:last-child");
      if (bar) bar.innerHTML = `${m ? "Returns " + m[1] : ""} <span class="chev">${state.slipOpen ? "▾" : "▴"}</span>`;
    }
  });
  document.addEventListener("change", e => {
    if (e.target.id === "arb-stake") { state.arbStake = Math.max(1, +e.target.value || 100); renderContent(); }
  });
  document.addEventListener("submit", e => {
    if (e.target.id === "comm-post-form") {
      e.preventDefault();
      const prof = (window.PO_ACCOUNT && window.PO_ACCOUNT.get()) || null;
      if (!prof || !prof.handle) { if (window.PO_ACCOUNT) window.PO_ACCOUNT.open(); return; }
      const sel = ($("#cm-sel")?.value || "").trim();
      const match = ($("#cm-match")?.value || "").trim();
      const o = parseFloat($("#cm-odds")?.value || "");
      const book = ($("#cm-book")?.value || "").trim();
      const reason = ($("#cm-reason")?.value || "").trim();
      const err = $("#cm-err");
      if (!sel || !isFinite(o) || o <= 1) { if (err) err.textContent = "Enter a bet selection and valid decimal odds above 1.00."; return; }
      if (/risk[- ]?free|guarantee|easy money|free money|sure thing|\bbanker\b|\block\b/i.test(sel + " " + reason)) {
        if (err) err.textContent = "Please avoid wording like 'guaranteed', 'risk-free', 'banker' or 'lock' (UK safer-gambling rules).";
        return;
      }
      state.commBets.unshift({
        id: "c_" + Date.now() + "_" + Math.random().toString(36).slice(2, 6),
        name: prof.name, handle: prof.handle, sel, match, odds: +o.toFixed(2), book, reason,
        likes: 1, liked: true,
        date: new Date().toLocaleDateString("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })
      });
      state.commDraft = null;
      LS.set("commBets", state.commBets);
      render();
      return;
    }
    if (e.target.id !== "bet-add-form") return;
    e.preventDefault();
    const sel = ($("#mb-sel")?.value || "").trim();
    const book = ($("#mb-book")?.value || "").trim();
    const o = parseFloat($("#mb-odds")?.value || "");
    const st = parseFloat($("#mb-stake")?.value || "");
    if (!sel || !isFinite(o) || o <= 1 || !isFinite(st) || st <= 0) return;
    state.myBets.unshift({
      id: "b_" + Date.now() + "_" + Math.random().toString(36).slice(2, 6),
      sel, match: "", book, odds: +o.toFixed(2), stake: +st.toFixed(2), status: "open",
      date: new Date().toLocaleDateString("en-GB", { day: "numeric", month: "short" })
    });
    LS.set("myBets", state.myBets);
    render();
  });

  window.addEventListener("po:profile", () => {
    state.fmt = LS.get("fmt", state.fmt);
    state.favTeams = LS.get("favTeams", state.favTeams);
    render();
  });
  document.querySelectorAll(".site-name").forEach(el => el.textContent = CFG.siteName);
  $("#threshold").textContent = pct(CFG.valueThreshold);
  setInterval(() => { if (!state.loading) { renderBanner(); } }, 60e3);
  load();
})();
