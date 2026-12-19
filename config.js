// OddsBoard settings. This is the only file you need to edit.
window.ODDS_CONFIG = {
  siteName: "OddsBoard",

  // Free key from https://the-odds-api.com. Leave empty to show sample data.
  // NOTE: a key put here is visible to anyone who opens the site. For a public
  // site, leave this empty and use fetch-odds.mjs instead (see README.md).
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

  // Paste your affiliate tracking links here once a bookmaker approves you.
  // Bookmakers with an empty link get no "Bet" button.
  affiliateLinks: {
    williamhill: "",
    paddypower: "",
    skybet: "",
    betfair_sb_uk: "",
    ladbrokes_uk: "",
    coral: "",
    betfred: "",
    unibet_uk: "",
    betvictor: "",
    betway: "",
    boylesports: "",
    livescorebet: ""
  }
};
