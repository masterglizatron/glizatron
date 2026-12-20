(() => {
  const lgEl = document.getElementById("lg");
  const outEl = document.getElementById("out");
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  let data = null;

  function render() {
    if (!data) return;
    const lg = lgEl.value;
    const now = Date.now();
    const rows = data.matches.filter(m => (lg === "all" || m.lg === lg) && Date.parse(m.ko) > now).slice(0, 12);
    if (!rows.length) { outEl.innerHTML = '<div class="msg">No upcoming matches priced right now.</div>'; return; }
    const base = data.siteUrl || "https://pitchsideodds.com/";
    outEl.innerHTML = `<table><thead><tr><th>Match (UK)</th><th class="n">Home</th><th class="n">Draw</th><th class="n">Away</th></tr></thead><tbody>` +
      rows.map(m => `<tr>
        <td><a class="m" href="${base}match/${esc(m.s)}.html" target="_blank" rel="noopener">${esc(m.h)} v ${esc(m.a)}</a><span class="sub">${esc(m.lgn)} · ${esc(m.when)}</span></td>
        <td class="n"><span class="od">${m.p[0].toFixed(2)}</span><span class="bk">${esc(m.b[0])}</span></td>
        <td class="n"><span class="od">${m.p[1].toFixed(2)}</span><span class="bk">${esc(m.b[1])}</span></td>
        <td class="n"><span class="od">${m.p[2].toFixed(2)}</span><span class="bk">${esc(m.b[2])}</span></td>
      </tr>`).join("") + `</tbody></table>`;
  }

  lgEl.addEventListener("change", render);
  fetch("https://pitchsideodds.com/data/widget.json", { cache: "no-store" })
    .then(r => r.json())
    .then(d => {
      data = d;
      for (const l of d.leagues || []) {
        const opt = document.createElement("option");
        opt.value = l.key; opt.textContent = l.name;
        lgEl.appendChild(opt);
      }
      render();
    })
    .catch(() => { outEl.innerHTML = '<div class="msg">Could not load live odds. Check your connection.</div>'; });
})();
