// Shared by every page: light/dark theme, visitor stats, and owner details from config.js.
(() => {
  "use strict";
  const CFG = window.ODDS_CONFIG || {};
  const root = document.documentElement;
  const getTheme = () => { try { return JSON.parse(localStorage.getItem("ob_theme")) || "dark"; } catch { return "dark"; } };
  root.dataset.theme = getTheme();

  // Visitor stats: cookie-free, and only on the public site.
  const local = location.protocol === "file:" || ["localhost", "127.0.0.1", "[::1]", ""].includes(location.hostname) || location.hostname.endsWith(".localhost");
  const an = CFG.analytics || {};
  let analyticsName = "";
  if (an.goatcounter) analyticsName = "GoatCounter";
  else if (an.cloudflareToken) analyticsName = "Cloudflare Web Analytics";
  if (!local && analyticsName) {
    const s = document.createElement("script");
    s.async = true;
    if (an.goatcounter) {
      s.src = "https://gc.zgo.at/count.js";
      s.dataset.goatcounter = `https://${encodeURIComponent(an.goatcounter)}.goatcounter.com/count`;
    } else {
      s.defer = true;
      s.src = "https://static.cloudflareinsights.com/beacon.min.js";
      s.dataset.cfBeacon = JSON.stringify({ token: an.cloudflareToken });
    }
    document.head.appendChild(s);
  }

  // ---- sign-up offers (from config.offers; hidden when there are none) ----
  const BOOK_NAMES = Object.assign({
    williamhill: "William Hill", paddypower: "Paddy Power", skybet: "Sky Bet", betfair_sb_uk: "Betfair Sportsbook",
    betway: "Betway", coral: "Coral", ladbrokes_uk: "Ladbrokes", boylesports: "BoyleSports", livescorebet: "LiveScore Bet",
    sport888: "888sport", leovegas: "LeoVegas", casumo: "Casumo", grosvenor: "Grosvenor", virginbet: "Virgin Bet",
    smarkets: "Smarkets", matchbook: "Matchbook", betfred_uk: "Betfred", betano_uk: "Betano", unibet_uk: "Unibet",
    betvictor: "BetVictor", betfair_ex_uk: "Betfair Exchange", bet365: "bet365"
  }, CFG.bookmakerNames || {});
  const escH = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const BANNED = /risk[- ]?free|guarantee|free money|can'?t lose|sure thing/i;
  function liveOffers() {
    const today = new Date().toISOString().slice(0, 10);
    return (Array.isArray(CFG.offers) ? CFG.offers : []).filter(o =>
      o && o.headline && o.terms && /^https:\/\//.test(o.link || "") &&
      (!o.expires || o.expires >= today) && !BANNED.test(o.headline + " " + o.terms) &&
      // An offer we haven't re-checked for 14 days hides itself, so stale offers never linger.
      (!o.checked || (Date.parse(today) - Date.parse(o.checked)) / 864e5 <= 14));
  }
  function offerCard(o) {
    const name = BOOK_NAMES[o.book] || o.book || "Bookmaker";
    return `<article class="offer">
      <div class="offer-top"><span class="offer-book">${escH(name)}</span><span class="offer-tag">New customers</span></div>
      <h3>${escH(o.headline)}</h3>
      <a class="go offer-go" href="${escH(o.link)}" target="_blank" rel="${o.affiliate ? "sponsored " : ""}nofollow noopener">Claim at ${escH(name)}</a>
      <p class="offer-terms"><b>18+.</b> ${escH(o.terms)} Please gamble responsibly.</p>
      ${o.checked ? `<p class="offer-checked">Offer checked ${escH(new Date(o.checked + "T12:00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" }))}. Terms can change: check them on ${escH(name)}'s site.</p>` : ""}
    </article>`;
  }
  function renderOffers() {
    const list = liveOffers();
    document.querySelectorAll("[data-offers]").forEach(box => {
      const n = parseInt(box.getAttribute("data-offers"), 10) || list.length;
      const wrap = box.closest("[data-offers-wrap]") || box;
      if (!list.length) {
        // data-offers-keep: show the section anyway, with its "coming soon" message.
        if (wrap.hasAttribute("data-offers-keep")) { wrap.hidden = false; box.hidden = true; } else wrap.hidden = true;
        return;
      }
      box.hidden = false;
      wrap.hidden = false;
      box.innerHTML = list.slice(0, n).map(offerCard).join("");
    });
    document.querySelectorAll("[data-if-offers]").forEach(el => { el.hidden = !list.length; });
    document.querySelectorAll("[data-if-no-offers]").forEach(el => { el.hidden = !!list.length; });
  }

  function renderNewsletter() {
    const nl = CFG.newsletter || {};
    const action = /^https:\/\//.test(nl.actionUrl || "") ? nl.actionUrl : "";
    const emailTo = (CFG.owner || {}).email || "hello@pitchsideodds.com";
    document.querySelectorAll("[data-newsletter]").forEach(box => {
      if (box.dataset.nlInit) return;
      box.dataset.nlInit = "1";
      box.innerHTML = `
        <div class="nl-head">
          <h3>Free Friday email: Bet of the Weekend &amp; best UK prices</h3>
          <p>One short email every Friday morning: our locked Bet of the Weekend, Monday's public track record, and the week's sharpest UK bookmaker margins. No spam, unsubscribe any time.</p>
        </div>
        <form class="nl-form"${action ? ` action="${escH(action)}" method="post" target="_blank"` : ""}>
          <input type="email" name="email" placeholder="you@example.com" aria-label="Email address for weekly newsletter" required autocomplete="email">
          <button type="submit" class="go">Subscribe free</button>
        </form>
        <p class="nl-msg muted" aria-live="polite">18+ only · Please gamble responsibly. Prefer instant updates? Join <a href="https://t.me/pitchsideodds" target="_blank" rel="noopener me">Telegram</a> or follow <a href="https://x.com/Pitchsideodds" target="_blank" rel="noopener me">@Pitchsideodds</a>.</p>`;
      const form = box.querySelector("form");
      const msg = box.querySelector(".nl-msg");
      form.addEventListener("submit", e => {
        const val = (form.querySelector("input").value || "").trim();
        if (!val || !val.includes("@")) { e.preventDefault(); return; }
        if (action) {
          msg.textContent = "Thanks — check your inbox to confirm your Friday email subscription.";
          return;
        }
        e.preventDefault();
        const subj = encodeURIComponent("Subscribe to Pitchside Odds Weekly");
        const body = encodeURIComponent(`Please add ${val} to the free Pitchside Odds Friday newsletter.\n\n(18+ confirmed)`);
        location.href = `mailto:${emailTo}?subject=${subj}&body=${body}`;
        msg.innerHTML = `Opening your email app to confirm <b>${escH(val)}</b> — or email <a href="mailto:${escH(emailTo)}">${escH(emailTo)}</a> directly. You can also get every pick on <a href="https://t.me/pitchsideodds" target="_blank" rel="noopener me">Telegram</a>.`;
      });
    });
  }

  function fill() {
    renderOffers();
    renderNewsletter();
    const owner = CFG.owner || {};
    document.querySelectorAll("[data-owner-name]").forEach(el => { if (owner.name) el.textContent = owner.name; });
    document.querySelectorAll("[data-owner-email]").forEach(el => {
      if (!owner.email) return;
      const a = document.createElement("a");
      a.href = "mailto:" + owner.email; a.textContent = owner.email;
      el.replaceChildren(a);
    });
    document.querySelectorAll("[data-if-owner]").forEach(el => { el.hidden = !owner.email; });
    document.querySelectorAll("[data-if-no-owner]").forEach(el => { el.hidden = !!owner.email; });
    document.querySelectorAll("[data-analytics-name]").forEach(el => { el.textContent = analyticsName; });
    document.querySelectorAll("[data-if-analytics]").forEach(el => { el.hidden = !analyticsName; });
    document.querySelectorAll("[data-if-no-analytics]").forEach(el => { el.hidden = !!analyticsName; });
    document.querySelectorAll("[data-site-name]").forEach(el => { if (CFG.siteName) el.textContent = CFG.siteName; });
    document.querySelectorAll("[data-theme-toggle]").forEach(btn => btn.addEventListener("click", () => {
      const t = root.dataset.theme === "dark" ? "light" : "dark";
      root.dataset.theme = t;
      try { localStorage.setItem("ob_theme", JSON.stringify(t)); } catch {}
    }));
    // Share button: the phone's share sheet where available, otherwise copy the link.
    document.querySelectorAll("[data-share]").forEach(btn => btn.addEventListener("click", async () => {
      const data = { title: btn.dataset.title || document.title, url: location.href };
      if (navigator.share) { try { await navigator.share(data); } catch {} return; }
      try { await navigator.clipboard.writeText(data.url); btn.textContent = "Link copied"; }
      catch { btn.textContent = "Copy the address bar"; }
      setTimeout(() => { btn.textContent = "Share"; }, 2000);
    }));
    // Show kick-off times in the visitor's own time zone.
    document.querySelectorAll("time[data-local]").forEach(el => {
      const d = new Date(el.getAttribute("datetime"));
      if (isNaN(d)) return;
      el.textContent = d.toLocaleString("en-GB", { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", fill); else fill();

  // Register installable PWA service worker on public HTTPS site (network-first for odds).
  if (!local && "serviceWorker" in navigator) {
    const me = document.currentScript || document.querySelector('script[src*="site.js"]');
    const base = me ? me.getAttribute("src").replace(/site\.js.*$/, "") : "./";
    window.addEventListener("load", () => {
      navigator.serviceWorker.register(base + "sw.js").catch(() => {});
    });
  }
})();
