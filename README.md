# Pitchside Odds

A football odds comparison site.

- **Matches:** best home, draw and away price for every match and who offers it, payout %, odds movement arrows, and a click-through table of every bookmaker
- **Bet slip:** click any price to add it. Singles use the best bookie for each pick. Accumulators are compared across bookies that price every leg.
- **Value bets:** prices above the fair price (bookmaker margins removed), with the maths shown
- **Dropping odds:** selections whose average price has fallen 5%+ since first seen
- **Sure bets:** arbitrage opportunities with a stake-split calculator
- **Bookmakers:** ranking by average payout and how often each has the best price
- **My bookmakers** filter, date filters, team search, decimal/fractional odds, light/dark mode. Settings and the bet slip are saved in the browser.

Odds movement is measured from the first price seen. With `fetch_odds.py` that's stored in the data files. In API-key mode it's stored in each visitor's browser.

It's plain HTML, CSS and JavaScript with no build step, so it can go on any static host (Netlify, Cloudflare Pages, GitHub Pages).

**To put it online for free, follow [GO-LIVE.md](GO-LIVE.md).** Made-up sample odds only appear on your own PC; the public site shows real data or an "updating" message.

## Files

| File | What it is |
|---|---|
| `config.js` | **The only file you need to edit:** site name, API key, leagues, affiliate links |
| `index.html`, `styles.css`, `app.js` | The site |
| `sample-data.js` | Made-up odds shown while no real data is set up |
| `fetch_odds.py` | Saves real odds to `data/` so your API key stays private |

## Run it on your PC

```powershell
py -m http.server 8000
```
Then open http://localhost:8000. Opening `index.html` directly works too, but `data/` files only load over http.

## Getting real odds

1. Sign up at https://the-odds-api.com for a free key (500 requests a month).
2. Pick **one** of these:
   - **Quick test:** paste the key into `apiKey` in `config.js`. The browser calls the API directly and caches the result for 15 minutes. Don't publish the site like this: anyone can read your key, and every visitor uses up your requests.
   - **For a public site:** leave `apiKey` empty and run `fetch_odds.py` on a schedule. It writes `data/<league>.json`, which the site reads.
     ```powershell
     $env:ODDS_API_KEY="your-key"; py fetch_odds.py
     ```

**Budgeting requests:** each run costs one request per league (7 by default). On the free plan that's about 70 runs a month, roughly two a day. For more often, cut the leagues or move to a paid plan.

## Affiliate links

Once a bookmaker's affiliate programme approves you, paste your tracking link into `affiliateLinks` in `config.js`. "Bet" buttons and links then appear for that bookmaker automatically, marked `rel="sponsored"`.

## Before going public (UK)

- Keep the 18+ and responsible-gambling notices; they're required for gambling affiliates.
- Read the affiliate rules from the Gambling Commission and the CAP/BCAP gambling advertising codes, and each bookmaker's affiliate terms.
- Add a privacy policy and cookie notice if you add analytics.
- Don't claim the site helps people win. It finds better prices, which only means losing less to the bookmaker's margin.
