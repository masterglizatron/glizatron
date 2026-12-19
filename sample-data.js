// Made-up odds in the same shape as The Odds API returns, used until an API key is set.
window.SAMPLE_ODDS = (() => {
  // Rough strength order, strongest first.
  const TEAMS = {
    soccer_epl: ["Arsenal","Liverpool","Manchester City","Chelsea","Newcastle United","Aston Villa","Tottenham Hotspur","Manchester United","Brighton","Crystal Palace","Nottingham Forest","Bournemouth","Brentford","Fulham","Everton","West Ham United","Wolverhampton Wanderers","Leeds United","Sunderland","Burnley"],
    soccer_efl_champ: ["Leicester City","Southampton","Ipswich Town","Middlesbrough","Coventry City","Sheffield United","West Brom","Norwich City","Bristol City","Watford","Wrexham","Millwall","Hull City","Stoke City","Swansea City","Preston North End","Birmingham City","QPR","Blackburn Rovers","Derby County","Charlton Athletic","Portsmouth","Oxford United","Sheffield Wednesday"],
    soccer_spain_la_liga: ["Real Madrid","Barcelona","Atlético Madrid","Athletic Bilbao","Villarreal","Real Betis","Real Sociedad","Celta Vigo","Sevilla","Girona","Osasuna","Valencia","Rayo Vallecano","Getafe","Mallorca","Espanyol","Alavés","Elche","Levante","Real Oviedo"],
    soccer_germany_bundesliga: ["Bayern Munich","Bayer Leverkusen","Borussia Dortmund","RB Leipzig","Eintracht Frankfurt","VfB Stuttgart","SC Freiburg","TSG Hoffenheim","Borussia Mönchengladbach","VfL Wolfsburg","Werder Bremen","Mainz 05","Union Berlin","FC Augsburg","FC Köln","Hamburger SV","FC St. Pauli","Heidenheim"],
    soccer_italy_serie_a: ["Inter Milan","Napoli","AC Milan","Juventus","Atalanta","AS Roma","Como","Lazio","Bologna","Fiorentina","Torino","Udinese","Genoa","Cagliari","Parma","Lecce","Sassuolo","Verona","Cremonese","Pisa"],
    soccer_france_ligue_one: ["Paris Saint Germain","Marseille","Monaco","Lille","Lyon","Nice","Lens","Strasbourg","Rennes","Toulouse","Brest","Nantes","Auxerre","Angers","Le Havre","Lorient","Paris FC","Metz"],
    soccer_uefa_champs_league: ["Real Madrid","Manchester City","Bayern Munich","Arsenal","Paris Saint Germain","Liverpool","Barcelona","Inter Milan","Chelsea","Atlético Madrid","Borussia Dortmund","Napoli","Juventus","Bayer Leverkusen","Benfica","PSV Eindhoven"]
  };
  const BOOKS = [
    ["williamhill","William Hill"],["paddypower","Paddy Power"],["skybet","Sky Bet"],
    ["betfair_sb_uk","Betfair Sportsbook"],["ladbrokes_uk","Ladbrokes"],["coral","Coral"],
    ["betfred","Betfred"],["unibet_uk","Unibet"],["betvictor","BetVictor"],
    ["betway","Betway"],["boylesports","BoyleSports"],["livescorebet","LiveScore Bet"]
  ];
  // Hours after midnight tonight.
  const SLOTS = [12.5, 15, 15, 15, 17.5, 38, 40.5, 91.75, 92, 116];

  function rng(seed) {
    return () => {
      seed = (seed + 0x6D2B79F5) | 0;
      let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  const hash = s => [...s].reduce((h, c) => (Math.imul(h, 31) + c.charCodeAt(0)) | 0, 7);
  function ladder(p) {
    const step = p < 3 ? 0.01 : p < 6 ? 0.05 : p < 15 ? 0.25 : 0.5;
    return Math.max(1.01, Math.round(p / step) * step);
  }

  function make(league) {
    const r = rng(hash(league));
    const names = TEAMS[league] || TEAMS.soccer_epl;
    const strength = Object.fromEntries(names.map((t, i) => [t, 1 - i / names.length]));
    const teams = [...names];
    for (let i = teams.length - 1; i > 0; i--) {
      const j = Math.floor(r() * (i + 1));
      [teams[i], teams[j]] = [teams[j], teams[i]];
    }
    const midnight = new Date(); midnight.setHours(24, 0, 0, 0);
    const now = new Date().toISOString();
    const events = [];
    const n = Math.min(SLOTS.length, Math.floor(teams.length / 2));

    for (let i = 0; i < n; i++) {
      const home = teams[2 * i], away = teams[2 * i + 1];
      const s = (strength[home] - strength[away]) * 1.8 + 0.25 + (r() - 0.5) * 0.4;
      const pD = Math.max(0.18, 0.28 - 0.07 * Math.abs(s));
      const pH = (1 - pD) / (1 + Math.exp(-1.6 * s));
      const probs = { [home]: pH, Draw: pD, [away]: 1 - pD - pH };

      const pick3 = () => [home, "Draw", away][Math.floor(r() * 3)];
      // One bookie slow to cut a price (a "value" price); sometimes two (can make a sure bet).
      const boosts = [];
      if (r() < 0.3) boosts.push({ book: Math.floor(r() * BOOKS.length), name: pick3() });
      if (r() < 0.05) boosts.push({ book: Math.floor(r() * BOOKS.length), name: pick3() });
      // Price movement since the market opened; sometimes one result is backed heavily.
      const mover = r() < 0.35 ? { name: pick3(), f: 1.08 + r() * 0.2 } : null;
      const bookmakers = [];
      BOOKS.forEach(([key, title], bi) => {
        if (r() < 0.15) return;
        const margin = 0.045 + r() * 0.045;
        const outcomes = [home, away, "Draw"].map(name => {
          let price = 1 / (probs[name] * (1 + margin) * (1 + (r() - 0.5) * 0.03));
          boosts.forEach(b => { if (b.book === bi && b.name === name) price *= 1.13; });
          const drift = mover && mover.name === name ? mover.f : 1 + (r() - 0.5) * 0.05;
          return { name, price: +ladder(price).toFixed(2), open_price: +ladder(price * drift).toFixed(2) };
        });
        bookmakers.push({ key, title, last_update: now, markets: [{ key: "h2h", last_update: now, outcomes }] });
      });

      // First two kick off later today, the rest over the coming days.
      const soon = new Date(Math.ceil((Date.now() + (2 + i * 2.5) * 3600e3) / 9e5) * 9e5);
      events.push({
        id: `${league}-${i}`,
        sport_key: league,
        commence_time: (i < 2 ? soon : new Date(midnight.getTime() + SLOTS[i] * 3600e3)).toISOString(),
        home_team: home,
        away_team: away,
        bookmakers
      });
    }
    return events;
  }

  return { make };
})();
