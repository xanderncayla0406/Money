"""Always-on watcher: no AI, polls every minute, writes alerts for Claude to review.

Sources
  every minute     presidential posts (trumpstruth.org archive of Truth Social)
                   price snapshot of oil, the market, volatility and watchlist stocks
  rotating ~1/min  Google News searches (Iran, Hormuz, oil, OPEC, tariffs, Fed, ...)
  every 5 minutes  White House presidential actions
                   daily moves vs the previous close (oil, energy, defense, tankers, gold, market)

It writes one JSON line per alert to paper/alerts.jsonl and a heartbeat to
paper/watcher.heartbeat. Start it detached:
    nohup python3 president_signals/watcher.py > president_signals/paper/watcher.log 2>&1 &
"""

from __future__ import annotations

import json
import subprocess
import re
import time
import traceback
from datetime import datetime
from pathlib import Path

import requests

import monitor as m

PAPER = m.PAPER
ALERTS = PAPER / "alerts.jsonl"
HEARTBEAT = PAPER / "watcher.heartbeat"
SEEN = PAPER / "watcher_seen.json"

NEWS_QUERIES = ["Trump Truth Social post", "Iran", "Strait of Hormuz", "oil prices", "OPEC", "Trump tariff",
                "Iran tanker attack", "Federal Reserve", "Israel Iran", "sanctions", "Iran talks",
                "Houthi Red Sea", "Trump announces", "strategic petroleum reserve", "stock market breaking", "Nvidia"]

# 15-minute move that counts as a shock, by symbol
PRICE_THRESH = {"CL=F": 0.015, "BZ=F": 0.015, "USO": 0.015, "XLE": 0.012, "SPY": 0.008,
                "QQQ": 0.010, "^VIX": 0.10, "GLD": 0.010, "NVDA": 0.025, "LMT": 0.02,
                "NOC": 0.02, "RTX": 0.02, "FRO": 0.03}
# move since the previous daily close that counts, so slow grinds get flagged too (checked every 5 minutes)
DAY_THRESH = {"CL=F": 0.03, "BZ=F": 0.03, "USO": 0.03, "XLE": 0.025, "LMT": 0.03, "NOC": 0.03,
              "RTX": 0.03, "FRO": 0.05, "GLD": 0.02, "SPY": 0.015, "QQQ": 0.02}
PRICE_COOLDOWN = 30 * 60
MAX_AGE_HOURS = 3
POST_MAX_AGE_HOURS = 24   # posts read late after an outage still count

STRONG = ["strike", "strikes", "attack", "missile", "drone", "hormuz", "closes", "closure", "closed",
          "blockade", "ceasefire", "cease-fire", "truce", "deal", "agreement", "tariff", "sanction",
          "opec", "cut", "explosion", "seized", "tanker", "invade", "nuclear", "emergency",
          "rate cut", "rate hike", "resign", "fired", "ban", "executive order", "halt", "suspend",
          # war and oil supply
          " mine", "escort", "navy", "warship", "retaliat", "assassinat", "target", "invasion", "war ",
          "talks", "deadlock", "collapse", "reopen", "pipeline", "refinery", "output", "production",
          "petroleum reserve", "surplus", "houthi", "red sea", "israel"]
COMPANY_HINT = re.compile(r"\b([A-Z][a-zA-Z&]+ (?:Inc|Corp|Corporation|Company)|[A-Z]{2,}[a-z]*)\b")


def load_seen() -> dict:
    if SEEN.exists():
        return json.loads(SEEN.read_text())
    return {"ids": [], "titles": [], "price_last": {}}


def save_seen(s: dict) -> None:
    s["ids"] = s["ids"][-5000:]
    s["titles"] = s["titles"][-3000:]
    SEEN.write_text(json.dumps(s))


def norm(title: str) -> str:
    t = re.sub(r"\s+-\s+[^-]+$", "", title.lower())          # drop " - Publisher"
    return " ".join(re.findall(r"[a-z0-9]+", t)[:10])


STOP = set("a an the of in on at to for and or but as by with from is are was were be has have had its it "
           "that this after over amid into says say said report reports could would will may new".split())
SAME_STORY = 0.5   # share of the shorter headline's content words that marks a story already alerted
STORY_HOURS = 12


def words(title: str) -> set:
    t = re.sub(r"\s+-\s+[^-]+$", "", title.lower())          # drop " - Publisher"
    return {w for w in re.findall(r"[a-z0-9]+", t) if w not in STOP and len(w) > 2}


def same_story(seen, title: str) -> bool:
    """True if a headline alerted in the last STORY_HOURS shares most of its words with this one."""
    now = time.time()
    seen["stories"] = [x for x in seen.get("stories", []) if now - x[0] < STORY_HOURS * 3600]
    w = words(title)
    for _, prev in seen["stories"]:
        prev = set(prev)
        shared = len(w & prev)
        # at least 3 content words in common, so a short new headline ("US strikes Iran") isn't swallowed
        if w and prev and shared >= 3 and shared / min(len(w), len(prev)) >= SAME_STORY:
            return True
    seen["stories"].append([now, sorted(w)])
    return False


def score(text: str) -> int:
    t = text.lower()
    return sum(1 for w in STRONG if w in t)


def alert(kind: str, **kw) -> None:
    row = {"time": m.now_et().isoformat(timespec="seconds"), "kind": kind, **kw}
    with ALERTS.open("a") as f:
        f.write(json.dumps(row) + "\n")
    print("ALERT", json.dumps(row)[:300], flush=True)


BRANCH = "ccr-ba74f2aa-4k76hw"
_last_sync = 0.0


def sync_alerts() -> None:
    """Commit and push paper/alerts.jsonl by itself, so new alerts reach GitHub without Claude spending a turn on it.
    Runs at most once a minute; a busy git index (Claude committing at the same moment) just waits for the next tick."""
    global _last_sync
    if time.time() - _last_sync < 60:
        return
    _last_sync = time.time()
    cwd = Path(__file__).resolve().parent
    def git(*a):
        return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, timeout=60)
    try:
        if not git("status", "--porcelain", "--", "paper/alerts.jsonl").stdout.strip():
            return
        msg = ("Watcher: new alerts (auto)\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n"
               "Claude-Session: https://claude.ai/code/session_01EZmKKqvsKgPFiB5bLNJNqL")
        if git("commit", "-q", "-m", msg, "--", "paper/alerts.jsonl").returncode == 0:
            git("push", "-q", "origin", BRANCH)
    except Exception as e:
        print(f"sync_alerts: {e}", flush=True)


def check_feed(seen, url, kind, first, min_score):
    for it in m.fetch_feed(url):
        if it["id"] in seen["ids"]:
            continue
        seen["ids"].append(it["id"])
        key = norm(it["title"])
        dup = key in seen["titles"]
        seen["titles"].append(key)
        if first or dup:
            continue
        # search results mix in old stories; only act on fresh ones
        max_age = POST_MAX_AGE_HOURS if kind == "post" else MAX_AGE_HOURS
        if it["when"] is None or (m.now_et() - it["when"]).total_seconds() > max_age * 3600:
            continue
        text = it["text"] if kind == "post" else it["title"]
        s = score(text)
        if kind == "post":
            # skip media-only posts and reposts with no words of his own
            if len(re.sub(r"https?://\S+|RT:", "", text).strip()) < 25:
                continue
            if re.match(r"\s*RT\s*@", text):     # reposts of other accounts
                continue
            s += 1
        if s >= min_score:
            if kind.startswith("news:") and same_story(seen, it["title"]):
                continue
            alert(kind, score=s, text=text[:600], link=it["link"],
                  published=it["when"].isoformat() if it["when"] else None)


def check_prices(seen, first):
    import yfinance as yf
    syms = list(PRICE_THRESH)
    df = yf.download(syms, period="1d", interval="1m", progress=False, auto_adjust=False,
                     prepost=True)
    if df is None or df.empty:
        return
    close = df["Close"]
    now = time.time()
    for s in syms:
        if s not in close:
            continue
        col = close[s].dropna()
        if len(col) < 18:
            continue
        # stock and ETF prints outside regular hours are thin and often bad; futures trade all night
        if not s.endswith("=F") and m.market_session(m.now_et()) != "open":
            continue
        # median of 3 bars at each end, so one bad print can't fake a move
        last, ago = float(col.iloc[-3:].median()), float(col.iloc[-18:-15].median())
        chg = last / ago - 1
        if abs(chg) >= PRICE_THRESH[s] and now - seen["price_last"].get(s, 0) > PRICE_COOLDOWN:
            seen["price_last"][s] = now
            if not first:
                alert("price", symbol=s, move_15m=round(chg, 4), last=round(last, 2),
                      as_of=str(col.index[-1]))


def check_day_moves(seen, first):
    import yfinance as yf
    syms = list(DAY_THRESH)
    df = yf.download(syms, period="5d", interval="1d", progress=False, auto_adjust=False)
    if df is None or df.empty:
        return
    close = df["Close"]
    done = seen.setdefault("day_alerts", [])
    for s in syms:
        if s not in close:
            continue
        col = close[s].dropna()
        if len(col) < 2:
            continue
        # after hours the feed sometimes drops today's bar and compares yesterday with the day before;
        # stocks and ETFs are checked only while the market is open, futures only on a current bar
        if not s.endswith("=F") and m.market_session(m.now_et()) != "open":
            continue
        if col.index[-1].date() < m.now_et().date():
            continue
        last, prev = float(col.iloc[-1]), float(col.iloc[-2])
        chg = last / prev - 1
        if abs(chg) < DAY_THRESH[s]:
            continue
        # the daily series has served a wrong prior close (Brent 91.40 when hourly bars ended the day at 88.5),
        # so confirm a candidate against the last hourly bar of the previous session before alerting
        hourly = yf.download(s, period="5d", interval="60m", progress=False, auto_adjust=False)
        if hourly is None or hourly.empty:
            continue
        h = hourly["Close"].squeeze().dropna()
        before = h[[ts.date() < col.index[-1].date() for ts in h.index]]
        if before.empty:
            continue
        prev = float(before.iloc[-1])
        chg = last / prev - 1
        if abs(chg) < DAY_THRESH[s]:
            continue
        key = f"{s}:{col.index[-1].date()}:{'up' if chg > 0 else 'down'}"
        if key not in done:
            done.append(key)
            if not first:
                alert("price_day", symbol=s, move_day=round(chg, 4), last=round(last, 2), prev_close=round(prev, 2))
    seen["day_alerts"] = done[-500:]

SETUPS = PAPER / "setups.json"


def check_setups(seen, first):
    """Level triggers for planned trades (paper/setups.json); each fires once, then the setup is vetted by hand."""
    import json as _json
    import yfinance as yf
    if not SETUPS.exists():
        return
    setups = _json.loads(SETUPS.read_text())
    fired = seen.setdefault("setups_fired", [])
    live = [x for x in setups if x["id"] not in fired]
    if not live:
        return
    syms = sorted({x["symbol"] for x in live})
    df = yf.download(syms, period="1d", interval="1m", progress=False, auto_adjust=False, prepost=True)
    if df is None or df.empty:
        return
    close = df["Close"]
    for x in live:
        s = x["symbol"]
        if s not in close:
            continue
        if not s.endswith("=F") and m.market_session(m.now_et()) != "open":
            continue
        col = close[s].dropna()
        if len(col) < 3:
            continue
        last = float(col.iloc[-3:].median())
        hit = ("above" in x and last >= x["above"]) or ("below" in x and last <= x["below"])
        if hit:
            fired.append(x["id"])
            alert("setup", symbol=s, setup=x["id"], last=round(last, 2), plan=x["plan"])


def main():
    PAPER.mkdir(parents=True, exist_ok=True)
    seen = load_seen()
    first = not seen["ids"]
    tick = 0
    while True:
        def guarded(fn, *args):
            try:
                fn(*args)
            except (requests.HTTPError, requests.Timeout, requests.ConnectionError) as e:
                # rate limits, timeouts and outages: skip this source this minute
                print(f"{m.now_et():%H:%M} {type(e).__name__}: {str(e)[:160]}", flush=True)
            except Exception:
                traceback.print_exc()

        guarded(check_feed, seen, m.FEEDS["post"], "post", first, 1)
        queries = NEWS_QUERIES if first else [NEWS_QUERIES[tick % len(NEWS_QUERIES)]]
        for q in queries:
            guarded(check_feed, seen, m.NEWS_QUERY.format(q=requests.utils.quote(q + " when:1d")),
                    f"news:{q}", first, 2)
        if first or tick % 5 == 0:
            guarded(check_feed, seen, m.FEEDS["white_house"], "white_house", first, 1)
        guarded(check_prices, seen, first)
        guarded(check_setups, seen, False)
        if first or tick % 5 == 0:
            guarded(check_day_moves, seen, first)
        first = False  # the first pass only marks what already exists as seen
        save_seen(seen)
        sync_alerts()
        HEARTBEAT.write_text(m.now_et().isoformat(timespec="seconds"))
        tick += 1
        time.sleep(60)


if __name__ == "__main__":
    main()
