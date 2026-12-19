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

  function fill() {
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
      el.textContent = d.toLocaleString(undefined, { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", fill); else fill();
})();
