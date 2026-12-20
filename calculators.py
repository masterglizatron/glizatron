"""Free football betting calculators built into calculators/ by build_pages.py.

Every calculator works offline in the browser (no external libraries), accepts both
decimal (e.g. 2.50) and fractional (e.g. 6/4, Evens) odds, and follows UK safer-gambling
rules (no promises of profit, no "guaranteed" or "risk-free" wording, 18+ helpline on every page).
"""

RG = """      <div class="callout warn">
        <p style="margin:0"><b>18+ only. Betting should be entertainment, not a way to make money.</b> Set a budget, never chase losses, and take a break if it stops being fun. Free, confidential help: 0808 8020 133, 24/7. <a href="../responsible-gambling.html">More help and tools</a>.</p>
      </div>"""

FOLLOW = ('<p class="follow-x">Get the Bet of the Weekend every Friday and the result every Monday: follow '
          '<a href="https://x.com/Pitchsideodds" target="_blank" rel="noopener me"><b>@Pitchsideodds</b> on X</a> or join us '
          '<a href="https://t.me/pitchsideodds" target="_blank" rel="noopener me">on <b>Telegram</b></a>.</p>'
          '<section class="nl-box" data-newsletter></section>')

# Shared odds-parsing and formatting helpers embedded in every calculator page.
COMMON_JS = r"""
  const parseOdds = raw => {
    if (raw == null) return NaN;
    const s = String(raw).trim().toLowerCase();
    if (!s) return NaN;
    if (s === "evens" || s === "evs" || s === "evn") return 2;
    if (s.includes("/")) {
      const p = s.split("/");
      if (p.length !== 2) return NaN;
      const n = parseFloat(p[0]), d = parseFloat(p[1]);
      return (n > 0 && d > 0) ? 1 + n / d : NaN;
    }
    const v = parseFloat(s);
    return (isFinite(v) && v > 1) ? v : NaN;
  };
  const parseNum = raw => {
    const v = parseFloat(String(raw ?? "").replace(/[£,\s]/g, ""));
    return isFinite(v) ? v : NaN;
  };
  const toFrac = dec => {
    if (!isFinite(dec) || dec <= 1) return "–";
    const x = dec - 1;
    if (Math.abs(x - 1) < 1e-4) return "Evens";
    let best = [Math.round(x), 1], err = Math.abs(x - Math.round(x));
    for (let den = 2; den <= 40; den++) {
      const num = Math.round(x * den), e = Math.abs(x - num / den);
      if (num > 0 && e < err - 1e-9) { best = [num, den]; err = e; }
    }
    return best[0] === best[1] ? "Evens" : `${best[0]}/${best[1]}`;
  };
  const gbp = x => (x < 0 ? "-£" : "£") + Math.abs(x).toFixed(2);
  const sg = x => (x > 0.004 ? "+£" : x < -0.004 ? "-£" : "£") + Math.abs(x).toFixed(2);
  const copySummary = (btn, text) => {
    if (!navigator.clipboard) return;
    navigator.clipboard.writeText(text).then(() => {
      const old = btn.textContent;
      btn.textContent = "Copied";
      setTimeout(() => { btn.textContent = old; }, 1400);
    }).catch(() => {});
  };
"""

CALCULATORS = [
    dict(
        slug="acca-calculator",
        title="Accumulator (acca) calculator: combined odds and payout",
        short="Accumulator calculator",
        desc="Free UK football accumulator calculator. Enter decimal or fractional odds, handle void selections, and see combined odds, total return, profit and implied win chance.",
        lead="Work out the combined odds, total return and profit on any football accumulator. Type decimal (2.50) or fractional (6/4, Evens) odds on each leg.",
        body=f"""
      <div class="calc-box" id="acca-app">
        <div class="calc-grid two">
          <label>Stake (£)<input id="a-stake" inputmode="decimal" value="10" autocomplete="off"></label>
          <div class="calc-actions-inline">
            <button type="button" class="calc-btn" id="a-add">+ Add leg</button>
            <button type="button" class="calc-btn ghost" id="a-reset">Reset</button>
            <button type="button" class="calc-btn ghost" id="a-copy">Copy summary</button>
          </div>
        </div>
        <div id="a-legs" class="calc-legs"></div>
        <div class="calc-kpis" id="a-out" aria-live="polite"></div>
      </div>

      <h2>How accumulator returns are calculated</h2>
      <p>Multiply the decimal odds of every winning selection together, then multiply by your stake. A <b>void</b> selection (for example, a postponed match) is settled at 1.00, so the rest of the acca stays alive as a smaller multiple. If any leg loses, the entire accumulator loses.</p>
      <table class="ref">
        <thead><tr><th>Example (£10 4-fold)</th><th>Decimal</th><th>Fractional</th><th>Running odds</th></tr></thead>
        <tbody>
          <tr><td>Leg 1</td><td>1.80</td><td>4/5</td><td>1.80</td></tr>
          <tr><td>Leg 2</td><td>2.10</td><td>11/10</td><td>3.78</td></tr>
          <tr><td>Leg 3</td><td>1.65</td><td>13/20</td><td>6.24</td></tr>
          <tr><td>Leg 4</td><td>2.20</td><td>6/5</td><td>13.72 (£137.21 back)</td></tr>
        </tbody>
      </table>

      <h2>Why comparing bookmakers matters on accas</h2>
      <p>Small price differences multiply across every leg. Use our live <a href="../">football odds table</a> to add matches straight to the built-in bet slip and see which single UK bookmaker pays the most for your full acca. For the maths behind margins and win chances, read our <a href="../guides/accumulators.html">accumulators guide</a>.</p>

      <script>
      (() => {{
        {COMMON_JS}
        const legsEl = document.getElementById("a-legs");
        const stakeEl = document.getElementById("a-stake");
        const outEl = document.getElementById("a-out");
        let legs = [
          {{ odds: "1.80", status: "won" }},
          {{ odds: "2.10", status: "won" }},
          {{ odds: "1.65", status: "won" }},
          {{ odds: "2.20", status: "won" }},
        ];
        let lastSummary = "";

        function renderLegs() {{
          legsEl.innerHTML = legs.map((l, i) => `
            <div class="calc-leg" data-i="${{i}}">
              <span class="leg-num">Leg ${{i + 1}}</span>
              <input class="leg-odds" inputmode="text" value="${{l.odds}}" placeholder="e.g. 2.10 or 11/10" aria-label="Leg ${{i + 1}} odds">
              <select class="leg-status" aria-label="Leg ${{i + 1}} status">
                <option value="won"${{l.status === "won" ? " selected" : ""}}>Won</option>
                <option value="void"${{l.status === "void" ? " selected" : ""}}>Void (1.00)</option>
                <option value="lost"${{l.status === "lost" ? " selected" : ""}}>Lost</option>
              </select>
              <button type="button" class="calc-del" aria-label="Remove leg ${{i + 1}}"${{legs.length <= 2 ? " disabled" : ""}}>×</button>
            </div>`).join("");
          calc();
        }}

        function calc() {{
          const stake = parseNum(stakeEl.value);
          if (!isFinite(stake) || stake < 0) {{
            outEl.innerHTML = '<p class="muted">Enter a valid stake.</p>';
            return;
          }}
          let comb = 1, active = 0, lost = false, bad = false;
          for (const l of legs) {{
            if (l.status === "lost") {{ lost = true; continue; }}
            if (l.status === "void") continue;
            const d = parseOdds(l.odds);
            if (!isFinite(d)) {{ bad = true; break; }}
            comb *= d;
            active++;
          }}
          if (bad) {{
            outEl.innerHTML = '<p class="muted">Enter decimal odds above 1.00 (e.g. 2.20) or fractional odds (e.g. 6/5, Evens) on every active leg.</p>';
            return;
          }}
          const ret = lost ? 0 : (active === 0 ? stake : stake * comb);
          const prof = ret - stake;
          const prob = (active > 0 && !lost) ? (100 / comb) : 0;
          const oddsTxt = lost ? "Lost" : (active === 0 ? "1.00 (All void)" : `${{comb.toFixed(2)}} (${{toFrac(comb)}})`);
          outEl.innerHTML = `
            <div class="calc-kpi"><span>Combined odds</span><b>${{oddsTxt}}</b></div>
            <div class="calc-kpi"><span>Total return</span><b>${{gbp(ret)}}</b></div>
            <div class="calc-kpi"><span>Profit / loss</span><b class="${{prof > 0 ? "good" : prof < 0 ? "bad" : ""}}">${{sg(prof)}}</b></div>
            <div class="calc-kpi"><span>Implied win chance</span><b>${{lost ? "0%" : (active ? prob.toFixed(2) + "%" : "–")}}</b></div>`;
          lastSummary = `${{legs.length}}-fold acca: ${{gbp(stake)}} at ${{oddsTxt}} -> returns ${{gbp(ret)}} (${{sg(prof)}}). Calculated at https://pitchsideodds.com/calculators/acca-calculator.html`;
        }}

        legsEl.addEventListener("input", e => {{
          const row = e.target.closest(".calc-leg");
          if (!row) return;
          const i = +row.dataset.i;
          if (e.target.classList.contains("leg-odds")) legs[i].odds = e.target.value;
          calc();
        }});
        legsEl.addEventListener("change", e => {{
          const row = e.target.closest(".calc-leg");
          if (!row) return;
          const i = +row.dataset.i;
          if (e.target.classList.contains("leg-status")) legs[i].status = e.target.value;
          calc();
        }});
        legsEl.addEventListener("click", e => {{
          const btn = e.target.closest(".calc-del");
          if (!btn || legs.length <= 2) return;
          legs.splice(+btn.closest(".calc-leg").dataset.i, 1);
          renderLegs();
        }});
        stakeEl.addEventListener("input", calc);
        document.getElementById("a-add").addEventListener("click", () => {{
          if (legs.length < 15) {{ legs.push({{ odds: "2.00", status: "won" }}); renderLegs(); }}
        }});
        document.getElementById("a-reset").addEventListener("click", () => {{
          stakeEl.value = "10";
          legs = [{{ odds: "1.80", status: "won" }}, {{ odds: "2.10", status: "won" }}, {{ odds: "1.65", status: "won" }}, {{ odds: "2.20", status: "won" }}];
          renderLegs();
        }});
        document.getElementById("a-copy").addEventListener("click", e => copySummary(e.currentTarget, lastSummary));
        renderLegs();
      }})();
      </script>
""",
    ),
    dict(
        slug="each-way-calculator",
        title="Each-way bet calculator: win and place returns",
        short="Each-way calculator",
        desc="Free UK each-way bet calculator. Enter stake per line, win odds (decimal or fractional) and place terms (1/2, 1/3, 1/4, 1/5) to see win and place returns.",
        lead="An each-way bet splits into two equal bets: one on your selection to win, and one to finish in the places. Enter your stake per line, odds and place fraction to see every outcome at once.",
        body=f"""
      <div class="calc-box" id="ew-app">
        <div class="calc-grid">
          <label>Stake per line (£)<input id="ew-stake" inputmode="decimal" value="5" autocomplete="off"></label>
          <label>Win odds (dec or frac)<input id="ew-odds" inputmode="text" value="11.00" autocomplete="off"></label>
          <label>Place terms
            <select id="ew-frac">
              <option value="0.5">1/2 odds</option>
              <option value="0.3333333333">1/3 odds</option>
              <option value="0.25" selected>1/4 odds</option>
              <option value="0.2">1/5 odds</option>
              <option value="0.1666666667">1/6 odds</option>
            </select>
          </label>
        </div>
        <div class="calc-kpis" id="ew-out" aria-live="polite"></div>
        <div id="ew-table" style="margin-top:12px"></div>
      </div>

      <h2>How each-way odds work</h2>
      <p>The place fraction applies to the <b>profit part</b> of the odds (decimal odds minus 1), then 1 is added back for your stake. At 11.00 (10/1) with 1/4 place terms, the place odds are 1 + (10 × 0.25) = <b>3.50 (5/2)</b>. A £5 each-way bet costs <b>£10</b> in total.</p>
      <p>Watch out on short prices: at 1/4 odds, any selection shorter than <b>5.00 (4/1)</b> returns less than your total combined stake if it only places. Read more in our <a href="../guides/each-way.html">each-way betting guide</a>.</p>

      <script>
      (() => {{
        {COMMON_JS}
        const stakeEl = document.getElementById("ew-stake");
        const oddsEl = document.getElementById("ew-odds");
        const fracEl = document.getElementById("ew-frac");
        const outEl = document.getElementById("ew-out");
        const tblEl = document.getElementById("ew-table");

        function calc() {{
          const s = parseNum(stakeEl.value);
          const d = parseOdds(oddsEl.value);
          const f = parseFloat(fracEl.value);
          if (!isFinite(s) || s <= 0 || !isFinite(d)) {{
            outEl.innerHTML = '<p class="muted">Enter a positive stake and valid win odds (e.g. 11.00 or 10/1).</p>';
            tblEl.innerHTML = "";
            return;
          }}
          const totalStake = s * 2;
          const placeOdds = 1 + (d - 1) * f;
          const winPart = s * d;
          const placePart = s * placeOdds;
          const winTotal = winPart + placePart;
          const winProf = winTotal - totalStake;
          const placeProf = placePart - totalStake;
          const note = placeProf < 0
            ? `<p class="muted" style="margin:8px 0 0">Note: at ${{d.toFixed(2)}} (${{toFrac(d)}}), placing without winning returns less than your ${{gbp(totalStake)}} total stake (${{sg(placeProf)}}).</p>`
            : "";
          outEl.innerHTML = `
            <div class="calc-kpi"><span>Total stake (2 bets)</span><b>${{gbp(totalStake)}}</b></div>
            <div class="calc-kpi"><span>Place odds</span><b>${{placeOdds.toFixed(2)}} (${{toFrac(placeOdds)}})</b></div>
            <div class="calc-kpi"><span>If it wins</span><b class="good">${{gbp(winTotal)}} (${{sg(winProf)}})</b></div>
            <div class="calc-kpi"><span>If it places only</span><b class="${{placeProf >= 0 ? "good" : "bad"}}">${{gbp(placePart)}} (${{sg(placeProf)}})</b></div>`;
          tblEl.innerHTML = `
            <table class="ref">
              <thead><tr><th>Outcome</th><th>Win part (${{gbp(s)}})</th><th>Place part (${{gbp(s)}})</th><th>Total back</th><th>Profit / loss</th></tr></thead>
              <tbody>
                <tr><td><b>Wins</b></td><td>${{gbp(winPart)}}</td><td>${{gbp(placePart)}}</td><td><b>${{gbp(winTotal)}}</b></td><td class="good">${{sg(winProf)}}</td></tr>
                <tr><td><b>Places only</b></td><td>£0.00</td><td>${{gbp(placePart)}}</td><td><b>${{gbp(placePart)}}</b></td><td class="${{placeProf >= 0 ? "good" : "bad"}}">${{sg(placeProf)}}</td></tr>
                <tr><td><b>Unplaced</b></td><td>£0.00</td><td>£0.00</td><td><b>£0.00</b></td><td class="bad">${{sg(-totalStake)}}</td></tr>
              </tbody>
            </table>${{note}}`;
        }}
        [stakeEl, oddsEl, fracEl].forEach(el => el.addEventListener("input", calc));
        fracEl.addEventListener("change", calc);
        calc();
      }})();
      </script>
""",
    ),
    dict(
        slug="no-vig-calculator",
        title="No-vig (fair odds) and bookmaker margin calculator",
        short="No-vig & margin calculator",
        desc="Free UK no-vig fair odds and bookmaker overround calculator. Remove the bookmaker's margin on 2-way or 3-way football markets to find true fair probabilities and value edges.",
        lead="Strip out the bookmaker's built-in margin (overround) on any 2-way or 3-way market to see the true fair price, payout percentage and implied probabilities.",
        body=f"""
      <div class="calc-box" id="nv-app">
        <div class="calc-seg" role="group" aria-label="Market type">
          <button type="button" data-way="3" class="on">3-way (Home / Draw / Away)</button>
          <button type="button" data-way="2">2-way (e.g. Over/Under, BTTS)</button>
        </div>
        <div class="calc-grid" id="nv-inputs">
          <label><span id="nv-l1">Home</span><input id="nv-o1" inputmode="text" value="2.10" autocomplete="off"></label>
          <label id="nv-w2"><span id="nv-l2">Draw</span><input id="nv-o2" inputmode="text" value="3.40" autocomplete="off"></label>
          <label><span id="nv-l3">Away</span><input id="nv-o3" inputmode="text" value="3.60" autocomplete="off"></label>
        </div>
        <div class="calc-kpis" id="nv-out" aria-live="polite"></div>
        <div id="nv-table" style="margin-top:12px"></div>
        <div class="calc-edge">
          <label>Check another bookmaker's price against selection 1's fair price (optional)
            <input id="nv-test" inputmode="text" placeholder="e.g. 2.30" autocomplete="off">
          </label>
          <div id="nv-edge-out" class="muted" style="margin-top:6px"></div>
        </div>
      </div>

      <h2>How no-vig fair odds work</h2>
      <p>Convert each selection's odds to an implied chance (1 ÷ decimal odds) and add them up. The amount above 100% is the <b>bookmaker's margin</b> (overround). Dividing each implied chance by that total scales the market back to 100%, giving the proportional <b>fair probability</b> and <b>fair price</b>.</p>
      <p>On Pitchside Odds, we estimate fair prices from betting exchange back/lay midpoints where liquid markets exist, and fall back to margin removal across bookmakers otherwise. See <a href="../best-bets.html">this weekend's best bets</a> or read our <a href="../guides/value-betting.html">value betting guide</a>.</p>

      <script>
      (() => {{
        {COMMON_JS}
        let ways = 3;
        const o1 = document.getElementById("nv-o1");
        const o2 = document.getElementById("nv-o2");
        const o3 = document.getElementById("nv-o3");
        const w2 = document.getElementById("nv-w2");
        const l1 = document.getElementById("nv-l1");
        const l3 = document.getElementById("nv-l3");
        const outEl = document.getElementById("nv-out");
        const tblEl = document.getElementById("nv-table");
        const testEl = document.getElementById("nv-test");
        const edgeEl = document.getElementById("nv-edge-out");

        document.querySelectorAll("#nv-app .calc-seg button").forEach(btn => {{
          btn.addEventListener("click", () => {{
            ways = +btn.dataset.way;
            document.querySelectorAll("#nv-app .calc-seg button").forEach(b => b.classList.toggle("on", b === btn));
            w2.hidden = ways === 2;
            l1.textContent = ways === 3 ? "Home" : "Selection 1";
            l3.textContent = ways === 3 ? "Away" : "Selection 2";
            if (ways === 2) {{ o1.value = "1.91"; o3.value = "1.91"; }}
            else {{ o1.value = "2.10"; o2.value = "3.40"; o3.value = "3.60"; }}
            calc();
          }});
        }});

        function calc() {{
          const items = ways === 3
            ? [["Home", parseOdds(o1.value)], ["Draw", parseOdds(o2.value)], ["Away", parseOdds(o3.value)]]
            : [["Selection 1", parseOdds(o1.value)], ["Selection 2", parseOdds(o3.value)]];
          if (items.some(x => !isFinite(x[1]))) {{
            outEl.innerHTML = '<p class="muted">Enter valid decimal (above 1.00) or fractional odds for every selection.</p>';
            tblEl.innerHTML = "";
            edgeEl.textContent = "";
            return;
          }}
          const imps = items.map(x => 1 / x[1]);
          const sum = imps.reduce((a, b) => a + b, 0);
          const margin = (sum - 1) * 100;
          const payout = (1 / sum) * 100;
          const quality = margin < 3 ? "Very tight" : margin < 5.5 ? "Competitive" : margin < 8 ? "Average" : "High margin";
          outEl.innerHTML = `
            <div class="calc-kpi"><span>Bookmaker margin</span><b class="${{margin <= 5 ? "good" : margin > 8 ? "bad" : ""}}">${{margin.toFixed(2)}}%</b></div>
            <div class="calc-kpi"><span>Theoretical payout</span><b>${{payout.toFixed(2)}}%</b></div>
            <div class="calc-kpi"><span>Overround total</span><b>${{(sum * 100).toFixed(2)}}%</b></div>
            <div class="calc-kpi"><span>Price competitiveness</span><b>${{quality}}</b></div>`;
          const rows = items.map((x, idx) => {{
            const fairP = imps[idx] / sum;
            const fairD = 1 / fairP;
            return `<tr><td><b>${{x[0]}}</b></td><td>${{x[1].toFixed(2)}}</td><td>${{(imps[idx] * 100).toFixed(1)}}%</td><td><b>${{(fairP * 100).toFixed(1)}}%</b></td><td><b>${{fairD.toFixed(2)}}</b> (${{toFrac(fairD)}})</td></tr>`;
          }}).join("");
          tblEl.innerHTML = `
            <table class="ref">
              <thead><tr><th>Outcome</th><th>Book odds</th><th>Implied %</th><th>Fair %</th><th>Fair odds</th></tr></thead>
              <tbody>${{rows}}</tbody>
            </table>`;
          const testD = parseOdds(testEl.value);
          if (isFinite(testD)) {{
            const fairP1 = imps[0] / sum;
            const edge = (testD * fairP1 - 1) * 100;
            edgeEl.innerHTML = `At <b>${{testD.toFixed(2)}}</b> vs fair price <b>${{(1 / fairP1).toFixed(2)}}</b>, estimated edge is <b class="${{edge >= 3 ? "good" : edge < 0 ? "bad" : ""}}">${{edge >= 0 ? "+" : ""}}${{edge.toFixed(2)}}%</b> (we flag value at +3% or above).`;
          }} else {{
            edgeEl.textContent = "";
          }}
        }}
        [o1, o2, o3, testEl].forEach(el => el.addEventListener("input", calc));
        calc();
      }})();
      </script>
""",
    ),
    dict(
        slug="arbitrage-calculator",
        title="Sure-bet (arbitrage) stake calculator",
        short="Sure-bet calculator",
        desc="Free UK arbitrage and sure-bet stake calculator for 2-way and 3-way football markets. Calculate exact stakes per outcome, combined payout percentage and projected return.",
        lead="Work out how to split a total stake across 2-way or 3-way odds so every outcome returns the same amount, and check whether the combined prices exceed 100%.",
        body=f"""
      <div class="calc-box" id="arb-app">
        <div class="calc-seg" role="group" aria-label="Market type">
          <button type="button" data-way="2" class="on">2-way market</button>
          <button type="button" data-way="3">3-way (Home / Draw / Away)</button>
        </div>
        <div class="calc-grid">
          <label>Total stake (£)<input id="ar-stake" inputmode="decimal" value="100" autocomplete="off"></label>
          <label><span id="ar-l1">Outcome 1 odds</span><input id="ar-o1" inputmode="text" value="2.10" autocomplete="off"></label>
          <label id="ar-w2" hidden><span id="ar-l2">Draw odds</span><input id="ar-o2" inputmode="text" value="3.60" autocomplete="off"></label>
          <label><span id="ar-l3">Outcome 2 odds</span><input id="ar-o3" inputmode="text" value="2.05" autocomplete="off"></label>
        </div>
        <div class="calc-kpis" id="ar-out" aria-live="polite"></div>
        <div id="ar-table" style="margin-top:12px"></div>
      </div>

      <h2>Important things to know about sure bets</h2>
      <ul>
        <li><b>Prices move fast.</b> If one bookmaker cuts its odds after you've placed the other leg, you can end up with an unhedged bet or a loss.</li>
        <li><b>Stake limits and voids.</b> Bookmakers may limit your stake, reject a bet, or void palpable pricing errors — and different bookmakers sometimes have different settlement rules (for example on abandoned games).</li>
        <li><b>Account restrictions.</b> Consistently backing off-market prices often leads UK bookmakers to restrict or close accounts.</li>
      </ul>
      <p>Pitchside Odds automatically checks for 100%+ combined payouts across 20+ UK bookmakers on the <a href="../">live odds board</a>.</p>

      <script>
      (() => {{
        {COMMON_JS}
        let ways = 2;
        const stakeEl = document.getElementById("ar-stake");
        const o1 = document.getElementById("ar-o1");
        const o2 = document.getElementById("ar-o2");
        const o3 = document.getElementById("ar-o3");
        const w2 = document.getElementById("ar-w2");
        const l1 = document.getElementById("ar-l1");
        const l3 = document.getElementById("ar-l3");
        const outEl = document.getElementById("ar-out");
        const tblEl = document.getElementById("ar-table");

        document.querySelectorAll("#arb-app .calc-seg button").forEach(btn => {{
          btn.addEventListener("click", () => {{
            ways = +btn.dataset.way;
            document.querySelectorAll("#arb-app .calc-seg button").forEach(b => b.classList.toggle("on", b === btn));
            w2.hidden = ways === 2;
            l1.textContent = ways === 3 ? "Home odds" : "Outcome 1 odds";
            l3.textContent = ways === 3 ? "Away odds" : "Outcome 2 odds";
            if (ways === 3) {{ o1.value = "2.60"; o2.value = "3.60"; o3.value = "3.10"; }}
            else {{ o1.value = "2.10"; o3.value = "2.05"; }}
            calc();
          }});
        }});

        function calc() {{
          const total = parseNum(stakeEl.value);
          const items = ways === 3
            ? [["Home", parseOdds(o1.value)], ["Draw", parseOdds(o2.value)], ["Away", parseOdds(o3.value)]]
            : [["Outcome 1", parseOdds(o1.value)], ["Outcome 2", parseOdds(o3.value)]];
          if (!isFinite(total) || total <= 0 || items.some(x => !isFinite(x[1]))) {{
            outEl.innerHTML = '<p class="muted">Enter a positive total stake and valid odds for every outcome.</p>';
            tblEl.innerHTML = "";
            return;
          }}
          const inv = items.map(x => 1 / x[1]);
          const sum = inv.reduce((a, b) => a + b, 0);
          const payout = (1 / sum) * 100;
          const ret = total / sum;
          const prof = ret - total;
          const roi = (prof / total) * 100;
          const isArb = sum < 1;
          outEl.innerHTML = `
            <div class="calc-kpi"><span>Status</span><b class="${{isArb ? "good" : "bad"}}">${{isArb ? "Sure bet (if all legs match)" : "No arbitrage (<100%)"}}</b></div>
            <div class="calc-kpi"><span>Combined payout</span><b class="${{isArb ? "good" : ""}}">${{payout.toFixed(2)}}%</b></div>
            <div class="calc-kpi"><span>Projected return</span><b>${{gbp(ret)}}</b></div>
            <div class="calc-kpi"><span>Projected profit / loss</span><b class="${{prof > 0 ? "good" : prof < 0 ? "bad" : ""}}">${{sg(prof)}} (${{roi >= 0 ? "+" : ""}}${{roi.toFixed(2)}}%)</b></div>`;
          const rows = items.map((x, idx) => {{
            const st = total * (inv[idx] / sum);
            const r = st * x[1];
            return `<tr><td><b>${{x[0]}}</b></td><td>${{x[1].toFixed(2)}} (${{toFrac(x[1])}})</td><td><b>${{gbp(st)}}</b></td><td>${{gbp(r)}}</td><td class="${{r - total > 0 ? "good" : "bad"}}">${{sg(r - total)}}</td></tr>`;
          }}).join("");
          tblEl.innerHTML = `
            <table class="ref">
              <thead><tr><th>Outcome</th><th>Odds</th><th>Stake</th><th>Return</th><th>Net</th></tr></thead>
              <tbody>${{rows}}</tbody>
            </table>`;
        }}
        [stakeEl, o1, o2, o3].forEach(el => el.addEventListener("input", calc));
        calc();
      }})();
      </script>
""",
    ),
    dict(
        slug="free-bet-calculator",
        title="Free bet and matched betting lay calculator",
        short="Free bet & lay calculator",
        desc="Free UK matched betting and free bet lay calculator (qualifying bet, SNR and SR). Enter back odds, lay odds and exchange commission to calculate lay stake and liability.",
        lead="Work out the exchange lay stake and liability for a qualifying bet, a stake-not-returned (SNR) free bet or a stake-returned (SR) free bet.",
        body=f"""
      <div class="calc-box" id="fb-app">
        <div class="calc-seg" role="group" aria-label="Bet type">
          <button type="button" data-mode="snr" class="on">Free bet (SNR)</button>
          <button type="button" data-mode="qual">Qualifying bet</button>
          <button type="button" data-mode="sr">Free bet (SR)</button>
        </div>
        <div class="calc-grid">
          <label>Back stake (£)<input id="fb-stake" inputmode="decimal" value="10" autocomplete="off"></label>
          <label>Bookmaker back odds<input id="fb-back" inputmode="text" value="5.00" autocomplete="off"></label>
          <label>Exchange lay odds<input id="fb-lay" inputmode="text" value="5.20" autocomplete="off"></label>
          <label>Exchange commission (%)<input id="fb-comm" inputmode="decimal" value="2" autocomplete="off"></label>
        </div>
        <div class="calc-actions-inline" style="margin-bottom:12px">
          <span class="muted" style="font-size:12.5px">Commission preset:</span>
          <button type="button" class="calc-btn ghost sm" data-comm="0">0%</button>
          <button type="button" class="calc-btn ghost sm" data-comm="2">2% (Smarkets / Matchbook)</button>
          <button type="button" class="calc-btn ghost sm" data-comm="5">5% (Betfair)</button>
        </div>
        <div class="calc-kpis" id="fb-out" aria-live="polite"></div>
        <div id="fb-table" style="margin-top:12px"></div>
      </div>

      <h2>SNR vs SR vs qualifying bets</h2>
      <ul>
        <li><b>Free bet (SNR — stake not returned):</b> the most common UK free bet. If the bet wins, you keep the winnings only, not the free bet token. Higher back/lay odds close together usually retain more of the token's face value, but require higher exchange liability.</li>
        <li><b>Qualifying bet:</b> a normal cash bet placed to unlock a promotion. Both back and lay outcomes usually show a small qualifying cost.</li>
        <li><b>Free bet (SR — stake returned):</b> less common; if the bet wins, the token amount is returned along with the profit.</li>
      </ul>
      <p><b>Watch out for practical risks:</b> exchange prices can move before your lay bet is matched, partial matches leave open exposure, and bookmakers can restrict accounts that only take promotional offers. Always check the full offer terms first (see our <a href="../offers.html">free bets guide</a> and <a href="../guides/lay-betting.html">lay betting guide</a>).</p>

      <script>
      (() => {{
        {COMMON_JS}
        let mode = "snr";
        const stakeEl = document.getElementById("fb-stake");
        const backEl = document.getElementById("fb-back");
        const layEl = document.getElementById("fb-lay");
        const commEl = document.getElementById("fb-comm");
        const outEl = document.getElementById("fb-out");
        const tblEl = document.getElementById("fb-table");

        document.querySelectorAll("#fb-app .calc-seg button").forEach(btn => {{
          btn.addEventListener("click", () => {{
            mode = btn.dataset.mode;
            document.querySelectorAll("#fb-app .calc-seg button").forEach(b => b.classList.toggle("on", b === btn));
            if (mode === "qual") {{ backEl.value = "2.00"; layEl.value = "2.04"; }}
            else {{ backEl.value = "5.00"; layEl.value = "5.20"; }}
            calc();
          }});
        }});
        document.querySelectorAll("#fb-app [data-comm]").forEach(btn => {{
          btn.addEventListener("click", () => {{ commEl.value = btn.dataset.comm; calc(); }});
        }});

        function calc() {{
          const B = parseNum(stakeEl.value);
          const b = parseOdds(backEl.value);
          const l = parseOdds(layEl.value);
          const comm = parseNum(commEl.value);
          const c = isFinite(comm) ? comm / 100 : NaN;
          if (!isFinite(B) || B <= 0 || !isFinite(b) || !isFinite(l) || !isFinite(c) || c < 0 || c >= 1 || l <= c) {{
            outEl.innerHTML = '<p class="muted">Enter valid stake, back odds, lay odds (above 1.00) and commission (0–99%).</p>';
            tblEl.innerHTML = "";
            return;
          }}
          const L = mode === "snr" ? (B * (b - 1)) / (l - c) : (B * b) / (l - c);
          const liab = L * (l - 1);
          const backProfit = mode === "sr" ? B * b : B * (b - 1);
          const netBackWins = backProfit - liab;
          const netLayWins = mode === "qual" ? (L * (1 - c) - B) : (L * (1 - c));
          const retPct = (netBackWins / B) * 100;
          const fourthLabel = mode === "qual" ? "Qualifying cost" : "Token retention";
          const fourthVal = mode === "qual" ? `${{sg(netBackWins)}} (${{retPct.toFixed(1)}}%)` : `${{retPct.toFixed(1)}}%`;
          outEl.innerHTML = `
            <div class="calc-kpi"><span>Lay stake to place</span><b>${{gbp(L)}}</b></div>
            <div class="calc-kpi"><span>Exchange liability</span><b>${{gbp(liab)}}</b></div>
            <div class="calc-kpi"><span>Projected outcome</span><b class="${{netBackWins >= 0 ? "good" : "bad"}}">${{sg(netBackWins)}}</b></div>
            <div class="calc-kpi"><span>${{fourthLabel}}</span><b>${{fourthVal}}</b></div>`;
          tblEl.innerHTML = `
            <table class="ref">
              <thead><tr><th>If...</th><th>Bookmaker</th><th>Exchange</th><th>Net total</th></tr></thead>
              <tbody>
                <tr><td><b>Back bet wins</b></td><td>${{sg(backProfit)}}</td><td>${{sg(-liab)}}</td><td class="${{netBackWins >= 0 ? "good" : "bad"}}"><b>${{sg(netBackWins)}}</b></td></tr>
                <tr><td><b>Lay bet wins</b></td><td>${{mode === "qual" ? sg(-B) : "£0.00"}}</td><td>${{sg(L * (1 - c))}}</td><td class="${{netLayWins >= 0 ? "good" : "bad"}}"><b>${{sg(netLayWins)}}</b></td></tr>
              </tbody>
            </table>`;
        }}
        [stakeEl, backEl, layEl, commEl].forEach(el => el.addEventListener("input", calc));
        calc();
      }})();
      </script>
""",
    ),
]


def build(bp, out_dir):
    """Write calculators/*.html into out_dir using build_pages' page template. Returns sitemap URLs."""
    cdir = out_dir / "calculators"
    cdir.mkdir(parents=True, exist_ok=True)
    base = f"{bp.SITE_URL}calculators/"
    urls = []
    others_all = CALCULATORS + [dict(slug="../how-odds-work", short="Odds converter")]
    for c in CALCULATORS:
        url = f"{base}{c['slug']}.html"
        related = "".join(
            f'<li><a href="{o["slug"]}.html">{bp.esc(o["short"])}</a></li>'
            for o in others_all if o is not c
        )
        app_ld = bp.json.dumps({
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": c["title"],
            "description": c["desc"],
            "url": url,
            "applicationCategory": "UtilityApplication",
            "operatingSystem": "Any",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "GBP"},
            "publisher": {"@type": "Organization", "name": bp.SITE_NAME, "url": bp.SITE_URL},
        }, ensure_ascii=False).replace("</", "<\\/")
        body = f"""    <p class="crumbs"><a href="../">Home</a> › <a href="./">Calculators</a> › {bp.esc(c["short"])}</p>
    {bp.crumbs_ld([("Home", bp.SITE_URL), ("Calculators", base), (c["short"], url)])}
    <script type="application/ld+json">{app_ld}</script>
    <article class="doc">
      <h1>{bp.esc(c["title"])}</h1>
      <p class="lead">{bp.esc(c["lead"])}</p>
{c["body"]}
{RG}
      {FOLLOW}
      <h2>More free betting calculators</h2>
      <ul>{related}</ul>
      <p><a class="go" href="../">Compare live football odds</a></p>
    </article>"""
        (cdir / f"{c['slug']}.html").write_text(
            bp.page(f"{c['title']} | {bp.SITE_NAME}", c["desc"], url, body, "../"), encoding="utf-8")
        urls.append(url)

    items = "".join(
        f'<li><a href="{c["slug"]}.html"><b>{bp.esc(c["short"])}</b></a><br><small>{bp.esc(c["desc"])}</small></li>'
        for c in CALCULATORS
    )
    hub = f"""    <p class="crumbs"><a href="../">Home</a> › Calculators</p>
    {bp.crumbs_ld([("Home", bp.SITE_URL), ("Calculators", base)])}
    <article class="doc">
      <h1>Free football betting calculators</h1>
      <p class="lead">Fast, ad-free UK betting calculators for accumulators, each-way bets, fair odds (no-vig), sure bets and free bet lay stakes. Decimal and fractional odds supported.</p>
      <ul class="guide-list">
        {items}
        <li><a href="../how-odds-work.html#converter"><b>Odds converter</b></a><br><small>Convert between fractional, decimal and American odds and see implied probability and returns.</small></li>
      </ul>
{RG}
      {FOLLOW}
      <p><a class="go" href="../">Compare live football odds</a></p>
    </article>"""
    (cdir / "index.html").write_text(
        bp.page(
            f"Free football betting calculators | {bp.SITE_NAME}",
            "Free UK betting calculators: accumulator calculator, each-way calculator, no-vig fair odds calculator, sure-bet arbitrage calculator, free bet lay calculator and odds converter.",
            base, hub, "../",
        ),
        encoding="utf-8",
    )
    return [base] + urls
