"""Auto-post Bet of the Weekend picks, settled results, sure bets and strong value prices to Telegram.

Runs in GitHub Actions after deploy when TELEGRAM_BOT_TOKEN is set as a repository secret.
Does nothing (exits 0) if TELEGRAM_BOT_TOKEN is missing, so deploys are never blocked.

Uses only the Python standard library. Tracks posted keys in data/tg_sent.json so the same
pick or alert is never sent twice, and caps value/sure-bet alerts at MAX_DAILY_ALERTS per day.

Test locally without sending:
    python telegram_post.py --dry-run
"""
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import build_pages as bp
import weekend

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
SENT_PATH = DATA / "tg_sent.json"
PICKS_PATH = DATA / "picks.json"
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "@pitchsideodds").strip() or "@pitchsideodds"
TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
DRY = "--dry-run" in sys.argv

MAX_DAILY_ALERTS = 2
MIN_VALUE_EDGE = 0.05   # 5%+ edge for an automatic alert (stricter than the 3% site badge)
MIN_VALUE_BOOKS = 6
MIN_ARB_PAYOUT = 1.005  # 100.5%+ combined payout
BANNED = re.compile(r"risk[- ]?free|guarantee|easy money|free money|sure thing|\bbanker\b|\block\b", re.I)
FOOTER = "Odds at time of posting; prices move. 18+ | Please gamble responsibly. National Gambling Helpline: 0808 8020 133."


def load_sent():
    try:
        j = json.loads(SENT_PATH.read_text(encoding="utf-8"))
        return j if isinstance(j, dict) else {"keys": [], "daily": {}}
    except Exception:
        return {"keys": [], "daily": {}}


def save_sent(sent):
    DATA.mkdir(parents=True, exist_ok=True)
    # Keep last 300 keys and last 14 days of daily counters
    sent["keys"] = sent.get("keys", [])[-300:]
    days = sorted(sent.get("daily", {}).keys())[-14:]
    sent["daily"] = {d: sent["daily"][d] for d in days}
    SENT_PATH.write_text(json.dumps(sent, indent=1) + "\n", encoding="utf-8")


def send_telegram(text):
    if BANNED.search(text):
        raise ValueError(f"Refused to send message containing banned wording: {BANNED.search(text).group(0)}")
    if DRY:
        print("--- DRY RUN TELEGRAM MESSAGE ---")
        print(text)
        print("--------------------------------")
        return True
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    body = json.dumps({"chat_id": CHAT_ID, "text": text, "disable_web_page_preview": False}).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        j = json.loads(resp.read().decode("utf-8"))
        if not j.get("ok"):
            raise RuntimeError(f"Telegram API error: {j}")
    return True


def collect_messages(sent):
    """Build list of (dedupe_key, is_alert, message_text) ready to post."""
    now = datetime.now(timezone.utc)
    today = now.date().isoformat()
    seen = set(sent.get("keys", []))
    alerts_today = int(sent.get("daily", {}).get(today, 0))
    out = []

    # 1. Bet of the Weekend lock & settled results from data/picks.json
    picks = weekend.load_picks(PICKS_PATH)
    won = sum(1 for p in picks if p.get("result") == "won")
    lost = sum(1 for p in picks if p.get("result") == "lost")
    pnl = sum(weekend.profit(p) for p in picks if p.get("result") in ("won", "lost"))

    for p in picks:
        wkey = p.get("weekend", "")
        if not wkey:
            continue
        lock_key = f"botw:{wkey}"
        ko = bp.parse_time(p["kickoff"])
        if p.get("result") is None and ko > now and lock_key not in seen:
            fair_pct = round(p["fair"] * 100)
            edge_pct = p["edge"] * 100
            kind_line = (
                f"That's {edge_pct:.1f}% above our fair price; the market gives it about {fair_pct}%."
                if p.get("kind") == "value"
                else f"No 3%+ value price this weekend, so this is the price closest to fair (market chance ~{fair_pct}%)."
            )
            msg = (
                f"Bet of the Weekend: {p['selection']} at {p['price']:.2f} with {p['book']} "
                f"({p['home']} v {p['away']}, {bp.when(ko)} UK).\n\n"
                f"{kind_line}\n\n"
                f"{bp.SITE_URL}best-bets.html\n\n{FOOTER}"
            )
            out.append((lock_key, False, msg))

        res = p.get("result")
        res_key = f"res:{wkey}"
        if res in ("won", "lost", "void") and res_key not in seen:
            score = f" ({p['score']})" if p.get("score") else ""
            msg = (
                f"Bet of the Weekend result: {p['selection']} at {p['price']:.2f} — {res}{score}.\n\n"
                f"Public record so far: {won} won, {lost} lost, {weekend.money(pnl)} at £{weekend.STAKE} a pick. "
                f"Every pick stays on the record.\n\n"
                f"{bp.SITE_URL}best-bets.html#record\n\n{FOOTER}"
            )
            out.append((res_key, False, msg))

    # 2. Live sure bets and strong value prices (capped per day)
    if alerts_today >= MAX_DAILY_ALERTS:
        return out

    arbs = []
    values = []
    for league in bp.LEAGUES:
        path = DATA / f"{league['key']}.json"
        if not path.exists():
            continue
        j = json.loads(path.read_text(encoding="utf-8"))
        for ev in j.get("events", []):
            if bp.parse_time(ev["commence_time"]) <= now:
                continue
            a = bp.analyse(ev)
            if not a:
                continue
            if len(a["books"]) >= 4 and a["payout"] >= MIN_ARB_PAYOUT:
                arbs.append((a["payout"], league, a))
            if len(a["books"]) >= MIN_VALUE_BOOKS:
                for i in range(3):
                    b = a["best"][i]
                    if b["edge"] >= MIN_VALUE_EDGE and 1.40 <= b["price"] <= 6.00:
                        values.append((b["edge"], league, a, i))

    arbs.sort(key=lambda x: -x[0])
    values.sort(key=lambda x: -x[0])

    for payout, league, a in arbs:
        if alerts_today >= MAX_DAILY_ALERTS:
            break
        k = f"arb:{a['slug']}"
        if k in seen:
            continue
        bh, bd, ba = a["best"]
        msg = (
            f"Sure-bet watch ({bp.pct(payout, 2)} combined payout): {a['names'][0]} v {a['names'][2]} "
            f"({league['name']}, {bp.when(a['kickoff'])} UK)\n\n"
            f"• {a['names'][0]}: {bh['price']:.2f} ({bh['books'][0]['title']})\n"
            f"• Draw: {bd['price']:.2f} ({bd['books'][0]['title']})\n"
            f"• {a['names'][2]}: {ba['price']:.2f} ({ba['books'][0]['title']})\n\n"
            f"Sure bets close quickly and can fail if a price changes or a stake is limited.\n"
            f"{bp.SITE_URL}match/{a['slug']}.html\n\n{FOOTER}"
        )
        out.append((k, True, msg))
        seen.add(k)
        alerts_today += 1

    for edge, league, a, i in values:
        if alerts_today >= MAX_DAILY_ALERTS:
            break
        k = f"val:{a['slug']}:{i}"
        if k in seen:
            continue
        b = a["best"][i]
        sel = "Draw" if i == 1 else f"{a['names'][i]} to win"
        msg = (
            f"Value price watch (+{edge * 100:.1f}% above fair): {sel} at {b['price']:.2f} "
            f"with {b['books'][0]['title']} ({a['names'][0]} v {a['names'][2]}, {bp.when(a['kickoff'])} UK).\n\n"
            f"Fair estimate: {1 / b['fair']:.2f} (~{round(b['fair'] * 100)}% chance across {len(a['books'])} bookmakers). "
            f"A value price is a mathematical estimate, not a prediction that the team will win.\n\n"
            f"{bp.SITE_URL}match/{a['slug']}.html\n\n{FOOTER}"
        )
        out.append((k, True, msg))
        seen.add(k)
        alerts_today += 1

    return out


def main():
    if not TOKEN and not DRY:
        print("TELEGRAM_BOT_TOKEN not set; skipping Telegram auto-post.")
        return
    sent = load_sent()
    msgs = collect_messages(sent)
    if not msgs:
        print("No new Telegram messages to post.")
        return
    today = datetime.now(timezone.utc).date().isoformat()
    posted = 0
    for key, is_alert, text in msgs:
        send_telegram(text)
        posted += 1
        if not DRY:
            sent.setdefault("keys", []).append(key)
            if is_alert:
                sent.setdefault("daily", {})[today] = int(sent["daily"].get(today, 0)) + 1
    if not DRY and posted:
        save_sent(sent)
    print(f"Telegram {'dry-run previewed' if DRY else 'posted'} {posted} message(s).")


if __name__ == "__main__":
    main()
