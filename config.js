// Pitchside Odds settings. This is the only file you need to edit.
window.ODDS_CONFIG = {
  siteName: "Pitchside Odds",

  // The site's public address, ending in "/". Used for match pages and the sitemap.
  // Change it if you move to your own domain.
  siteUrl: "https://pitchsideodds.com/",

  // Shown on the About, Privacy and Terms pages. Affiliate programmes expect a way
  // to contact you. Note: this repository is public, so anything here is public too.
  owner: {
    name: "",      // your name or business name
    email: "hello@pitchsideodds.com"      // forwards to the owner's private inbox (Cloudflare Email Routing)
  },

  // Cookie-free visitor stats. Fill in ONE of these after signing up (both are free):
  //  - GoatCounter (goatcounter.com): your site code, e.g. "pitchsideodds" for pitchsideodds.goatcounter.com
  //  - Cloudflare Web Analytics (cloudflare.com/web-analytics): the token from its JS snippet
  analytics: {
    goatcounter: "",
    cloudflareToken: "a80bf6bd8ff542ac86efb92534cebe5f"
  },

  // Monthly newsletter sign-up box & Account opt-in (shown across the site).
  // Paste a free Buttondown, Beehiiv, MailerLite or Substack embed/form URL into actionUrl
  // to collect subscribers directly; leave empty to use a one-click email fallback to owner.email.
  newsletter: {
    actionUrl: "",
    provider: ""
  },

  // Optional free Supabase backend for multi-user cross-device accounts, newsletter list & live
  // shared Community Bets feed. Leave empty to run purely in the visitor's browser (zero server).
  backend: {
    supabaseUrl: "",
    supabaseAnonKey: ""
  },

  // Free key from https://the-odds-api.com. Leave empty to show sample data.
  // NOTE: a key put here is visible to anyone who opens the site. For a public
  // site, leave this empty: the GitHub workflow fetches odds with fetch_odds.py.
  apiKey: "",

  region: "uk",          // uk, eu, us, au
  cacheMinutes: 15,      // how long the browser reuses odds before asking the API again

  // A price is highlighted when it beats the market's fair price by at least this much.
  valueThreshold: 0.03,  // 3%

  // color = the league's accent colour on the site.
  leagues: [
    { key: "soccer_epl",                 name: "Premier League",   color: "#b06bff" },
    { key: "soccer_efl_champ",           name: "Championship",     color: "#4fa3ff" },
    { key: "soccer_spain_la_liga",       name: "La Liga",          color: "#ff6b6b" },
    { key: "soccer_germany_bundesliga",  name: "Bundesliga",       color: "#ff9f43" },
    { key: "soccer_italy_serie_a",       name: "Serie A",          color: "#2fd4ff" },
    { key: "soccer_france_ligue_one",    name: "Ligue 1",          color: "#c6f432" },
    { key: "soccer_uefa_champs_league",  name: "Champions League", color: "#ffd84a" }
  ],

  // Betting exchanges charge commission on winnings, so their prices are reduced by it
  // before comparing. Standard UK rates; change them if the exchanges change theirs.
  exchangeCommission: {
    smarkets: 0.02,
    matchbook: 0.02
  },

  // Bookmakers left off the site completely because they have no UK affiliate programme
  // open to new partners (checked 21 Dec 2026): Betfair closed its UK/IE programme on
  // 1 July 2025, Sky Bet has been invite-only since 2017, Paddy Power's partner site is
  // parked, and Casumo's programme is casino-only. Their prices are dropped when odds are
  // fetched, when pages are built and in the browser. Remove a key to show it again.
  excludedBookmakers: ["betfair_ex_uk", "betfair_sb_uk", "paddypower", "skybet", "casumo"],

  // Clearer names for bookmakers whose feed name is confusing.
  bookmakerNames: {
    betano_uk: "Betano",
    unibet_uk: "Unibet",
    betfred_uk: "Betfred",
    betvictor: "BetVictor"
  },

  // Paste your affiliate tracking links here once a bookmaker approves you.
  // Bookmakers with an empty link get no "Bet" button.
  affiliateLinks: {
    williamhill: "",
    ladbrokes_uk: "",
    coral: "",
    betfred_uk: "",
    unibet_uk: "",
    betvictor: "",
    betway: "",
    boylesports: "",
    livescorebet: "",
    betano_uk: "",
    sport888: "",
    leovegas: "",
    grosvenor: "",
    virginbet: "",
    smarkets: "",
    matchbook: ""
  },

  // Where a "Bet" button goes when there's no affiliate link and the odds feed gave no
  // direct bet-slip link for that bookmaker: its football page. Plain links, not affiliate.
  bookmakerSites: {
    williamhill: "https://sports.williamhill.com/betting/en-gb/football",
    betway: "https://betway.com/gb/en/sports/cat/soccer",
    coral: "https://www.coral.co.uk/en/sports/sport/football",
    ladbrokes_uk: "https://www.ladbrokes.com/en/sports/sport/football",
    boylesports: "https://www.boylesports.com/sports/football",
    livescorebet: "https://www.livescorebet.com/uk/sports/football/",
    sport888: "https://www.888sport.com/football/",
    leovegas: "https://www.leovegas.co.uk/",
    grosvenor: "https://www.grosvenorcasinos.com/sport",
    virginbet: "https://www.virginbet.com/sport/football/",
    smarkets: "https://smarkets.com/sport/football",
    matchbook: "https://www.matchbook.com/events/soccer",
    betfred_uk: "https://www.betfred.com/sport/football",
    unibet_uk: "https://www.unibet.co.uk/betting/odds/football",
    betvictor: "https://www.betvictor.com/en-gb/sports/football",
    bet365: "https://www.bet365.com/",
    betano_uk: "https://www.betano.co.uk/"
  },

  // Sign-up offers. Only add REAL offers your affiliate manager gives you, copied
  // word for word with their significant terms. An offer shows only if it has a
  // headline, terms and a link, and it disappears automatically after "expires".
  // UK rules: wagering max 10x the bonus, no mixed casino + sports offers, and
  // never call an offer "free money", "risk-free" or "guaranteed".
  // Example (copy, fill in, remove the //):
  // { book: "betfred_uk", headline: "Bet £10, get £30 in free bets",
  //   terms: "New customers only. Min deposit £10. Min odds 2.0. Free bets expire in 7 days. Full T&Cs apply.",
  //   link: "https://your-affiliate-link", affiliate: true, checked: "2027-01-10", expires: "2027-01-31" },
  // "checked" is the date someone last compared the offer with the bookmaker's own page.
  // An offer hides itself 14 days after that, so re-check offers every fortnight.
  // Set affiliate: true only for an affiliate tracking link.
  offers: []
};
