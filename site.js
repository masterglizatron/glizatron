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
          <h3>Free Monthly Newsletter: margins report, track record &amp; big-event odds</h3>
          <p>One clean monthly roundup: which UK bookmakers paid out the most, our full Bet of the Weekend track record, and upcoming big fixtures. No spam, unsubscribe any time.</p>
        </div>
        <form class="nl-form"${action ? ` action="${escH(action)}" method="post" target="_blank"` : ""}>
          <input type="email" name="email" placeholder="you@example.com" aria-label="Email address for monthly newsletter" required autocomplete="email">
          <button type="submit" class="go">Subscribe free</button>
        </form>
        <p class="nl-msg muted" aria-live="polite">18+ only · Please gamble responsibly. For weekly picks, follow <a href="https://x.com/Pitchsideodds" target="_blank" rel="noopener me">@Pitchsideodds on X</a> or join <a href="https://t.me/pitchsideodds" target="_blank" rel="noopener me">Telegram</a>.</p>`;
      const form = box.querySelector("form");
      const msg = box.querySelector(".nl-msg");
      form.addEventListener("submit", e => {
        const val = (form.querySelector("input").value || "").trim();
        if (!val || !val.includes("@")) { e.preventDefault(); return; }
        if (action) {
          msg.textContent = "Thanks — check your inbox to confirm your monthly newsletter subscription.";
          return;
        }
        e.preventDefault();
        const subj = encodeURIComponent("Subscribe to Pitchside Odds Monthly Newsletter");
        const body = encodeURIComponent(`Please add ${val} to the free Pitchside Odds monthly newsletter.\n\n(18+ confirmed)`);
        location.href = `mailto:${emailTo}?subject=${subj}&body=${body}`;
        msg.innerHTML = `Opening your email app to confirm <b>${escH(val)}</b> — or email <a href="mailto:${escH(emailTo)}">${escH(emailTo)}</a> directly.`;
      });
    });
  }

  // ---- Member Account (free profile + Monthly Newsletter opt-in, works on every page) ----
  const getProfile = () => { try { return JSON.parse(localStorage.getItem("ob_profile") || "null"); } catch { return null; } };
  const saveProfile = p => {
    try {
      if (p) localStorage.setItem("ob_profile", JSON.stringify(p));
      else localStorage.removeItem("ob_profile");
    } catch {}
    window.dispatchEvent(new CustomEvent("po:profile", { detail: p }));
  };

  function updateAccountButtons() {
    const p = getProfile();
    document.querySelectorAll("[data-account-btn]").forEach(btn => {
      if (p && p.handle) {
        btn.classList.add("in");
        btn.innerHTML = `<span class="acct-av">${escH((p.name || p.handle)[0] || "P")}</span><span>@${escH(p.handle)}</span>`;
        btn.title = `Signed in as @${p.handle} — click to manage account`;
      } else {
        btn.classList.remove("in");
        btn.innerHTML = `<span>Sign in</span>`;
        btn.title = "Create a free Pitchside Odds account";
      }
    });
  }

  function openAccountModal() {
    let modal = document.getElementById("po-acct-modal");
    if (!modal) {
      modal = document.createElement("div");
      modal.id = "po-acct-modal";
      modal.className = "modal";
      document.body.appendChild(modal);
      modal.addEventListener("click", e => { if (e.target === modal) modal.hidden = true; });
    }
    const p = getProfile() || {};
    const fmt = (() => { try { return JSON.parse(localStorage.getItem("ob_fmt") || '"dec"'); } catch { return "dec"; } })();
    const emailTo = (CFG.owner || {}).email || "hello@pitchsideodds.com";
    const nlAction = /^https:\/\//.test((CFG.newsletter || {}).actionUrl || "") ? CFG.newsletter.actionUrl : "";

    modal.hidden = false;
    modal.innerHTML = `<div class="sheet" role="dialog" aria-modal="true" aria-labelledby="po-acct-title">
      <div class="sheet-head">
        <h3 id="po-acct-title">${p.handle ? "Your Pitchside Odds account" : "Create your free account"}</h3>
        <button class="x" type="button" data-po-close aria-label="Close">×</button>
      </div>
      <p class="note">${p.handle ? "Manage your profile, favourite club, odds format and monthly newsletter preference." : "Personalise your odds board, post bets to the Community feed, and optionally join our free Monthly Newsletter. 18+ only."}</p>
      <form class="acct-form" id="po-acct-form">
        <div class="acct-row">
          <label>Display name<input type="text" id="pa-name" value="${escH(p.name || "")}" placeholder="e.g. Jake" maxlength="32" required></label>
          <label>Handle (shown on Community bets)<input type="text" id="pa-handle" value="${escH(p.handle || "")}" placeholder="e.g. jake_b" maxlength="24" required></label>
        </div>
        <div class="acct-row">
          <label>Email (for monthly newsletter)<input type="email" id="pa-email" value="${escH(p.email || "")}" placeholder="you@example.com"></label>
          <label>Favourite club (optional)<input type="text" id="pa-club" value="${escH(p.club || "")}" placeholder="e.g. Arsenal" maxlength="40"></label>
        </div>
        <label>Preferred odds format
          <select id="pa-fmt">
            <option value="dec"${fmt !== "frac" ? " selected" : ""}>Decimal (2.50)</option>
            <option value="frac"${fmt === "frac" ? " selected" : ""}>Fractional (6/4)</option>
          </select>
        </label>
        <label class="acct-check">
          <input type="checkbox" id="pa-nl"${p.newsletter ? " checked" : ""}>
          <span><b>Subscribe to our free Monthly Newsletter</b><br><small class="muted">One clean email a month: UK bookmaker margins report, Bet of the Weekend track record &amp; major fixtures. Unsubscribe any time.</small></span>
        </label>
        <div id="pa-status" class="muted" style="font-size:12.5px"></div>
        <div class="acct-foot">
          ${p.handle ? `<button type="button" class="link" id="pa-signout">Sign out</button>` : `<span class="muted" style="font-size:12px">18+ · Stored privately in your browser</span>`}
          <button type="submit" class="btn">${p.handle ? "Save changes" : "Create account"}</button>
        </div>
      </form>
    </div>`;

    modal.querySelector("[data-po-close]").addEventListener("click", () => { modal.hidden = true; });
    const signout = modal.querySelector("#pa-signout");
    if (signout) {
      signout.addEventListener("click", () => {
        saveProfile(null);
        updateAccountButtons();
        modal.hidden = true;
      });
    }
    modal.querySelector("#po-acct-form").addEventListener("submit", e => {
      e.preventDefault();
      const name = (modal.querySelector("#pa-name").value || "").trim();
      const handle = (modal.querySelector("#pa-handle").value || "").trim().replace(/^@+/, "").replace(/[^a-zA-Z0-9_.-]/g, "");
      const email = (modal.querySelector("#pa-email").value || "").trim();
      const club = (modal.querySelector("#pa-club").value || "").trim();
      const prefFmt = modal.querySelector("#pa-fmt").value;
      const newsletter = modal.querySelector("#pa-nl").checked;
      const st = modal.querySelector("#pa-status");
      if (!name || !handle) { st.textContent = "Please enter a display name and handle."; return; }
      if (newsletter && (!email || !email.includes("@"))) { st.textContent = "Enter your email address above to opt into the Monthly Newsletter."; return; }

      const profile = { name, handle, email, club, newsletter, updated: new Date().toISOString() };
      saveProfile(profile);
      try { localStorage.setItem("ob_fmt", JSON.stringify(prefFmt)); } catch {}
      if (club) {
        try {
          const favs = JSON.parse(localStorage.getItem("ob_favTeams") || "[]");
          if (!favs.includes(club)) { favs.push(club); favs.sort(); localStorage.setItem("ob_favTeams", JSON.stringify(favs)); }
        } catch {}
      }
      updateAccountButtons();

      if (newsletter && email) {
        if (nlAction) {
          st.innerHTML = `Account saved for <b>@${escH(handle)}</b>. <a href="${escH(nlAction)}" target="_blank" rel="noopener">Confirm your Monthly Newsletter sign-up →</a>`;
        } else {
          const subj = encodeURIComponent("Subscribe to Pitchside Odds Monthly Newsletter");
          const body = encodeURIComponent(`Please add ${email} (@${handle}) to the free Pitchside Odds monthly newsletter.\n\n(18+ confirmed)`);
          st.innerHTML = `Account saved for <b>@${escH(handle)}</b>! <a href="mailto:${escH(emailTo)}?subject=${subj}&body=${body}">Tap here to confirm your Monthly Newsletter email →</a>`;
        }
      } else {
        modal.hidden = true;
      }
    });
  }
  window.PO_ACCOUNT = { get: getProfile, open: openAccountModal };

  function initAccount() {
    updateAccountButtons();
    document.addEventListener("click", e => {
      if (e.target.closest("[data-account-btn]")) openAccountModal();
    });
    window.addEventListener("po:profile", updateAccountButtons);
    document.addEventListener("keydown", e => {
      const m = document.getElementById("po-acct-modal");
      if (e.key === "Escape" && m && !m.hidden) m.hidden = true;
    });
  }

  function fill() {
    renderOffers();
    renderNewsletter();
    initAccount();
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
