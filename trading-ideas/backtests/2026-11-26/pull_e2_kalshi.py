#!/usr/bin/env python3
"""Pull Kalshi KXFEDDECISION five-leg daily candles for E2 (r31).
Free public API, no key. Tries historical endpoint for settled meetings,
live endpoint for 26OCT/26DEC. Saves raw per-leg JSON + consolidated prices.
"""
import json, os, time, urllib.request, urllib.error, urllib.parse
from datetime import datetime, timezone

ROUND = "_work/2026-11-26-daily-digging"
PROBES = os.path.join(ROUND, "probes")
OUT = os.path.join(PROBES, "kalshi_e2")
os.makedirs(OUT, exist_ok=True)

BASE = "https://external-api.kalshi.com/trade-api/v2"

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < 2:
                time.sleep(2 * (attempt + 1))
                continue
            return {"error": f"HTTP {e.code}"}
        except Exception as e:
            if attempt < 2:
                time.sleep(2 * (attempt + 1))
                continue
            return {"error": str(e)}
    return {"error": "retries exhausted"}

def ts(s):
    return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())

# --- meeting table from settled file (hunter's pull, 2026-11-26) ---
settled = json.load(open(os.path.join(PROBES, "kalshi_hist_feddecision_all.json")))
meetings = {}  # event_ticker -> {"close": date, "legs": {suffix: ticker}, "source": "historical"}
for m in settled:
    ev = m["event_ticker"]
    if ev in ("FEDDECISION-24JAN", "FEDDECISION-23MAY"):
        continue  # duplicate mis-listing; non-standard 6-leg structure
    suffix = m["ticker"].rsplit("-", 1)[-1]
    meetings.setdefault(ev, {"close": m["close_time"][:10],
                             "open": m["open_time"][:10], "legs": {}})["legs"][suffix] = m["ticker"]

# live meetings (not in settled file)
meetings["KXFEDDECISION-26OCT"] = {"close": "2026-10-28", "open": "2025-10-01",
    "legs": {"C26": "KXFEDDECISION-26OCT-C26", "C25": "KXFEDDECISION-26OCT-C25",
             "H0": "KXFEDDECISION-26OCT-H0", "H25": "KXFEDDECISION-26OCT-H25",
             "H26": "KXFEDDECISION-26OCT-H26"}, "source": "live"}
meetings["KXFEDDECISION-26DEC"] = {"close": "2026-12-09", "open": "2025-10-06",
    "legs": {"C26": "KXFEDDECISION-26DEC-C26", "C25": "KXFEDDECISION-26DEC-C25",
             "H0": "KXFEDDECISION-26DEC-H0", "H25": "KXFEDDECISION-26DEC-H25",
             "H26": "KXFEDDECISION-26DEC-H26"}, "source": "live"}

# suffix -> bp weight (frozen per PRE_REGISTER)
W = {"C26": -50, "C>25": -50, "C24": -50, "C25": -25, "H0": 0,
     "H25": 25, "H26": 50, "H>25": 50}

def fetch_leg(ticker, start_s, end_s, source):
    start, end = ts(start_s + "T00:00:00Z"), ts(end_s + "T23:59:59Z")
    enc = urllib.parse.quote(ticker, safe="")
    urls = []
    if source == "historical":
        urls.append(f"{BASE}/historical/markets/{enc}/candlesticks?start_ts={start}&end_ts={end}&period_interval=1440")
        urls.append(f"{BASE}/series/KXFEDDECISION/markets/{enc}/candlesticks?start_ts={start}&end_ts={end}&period_interval=1440")
    else:
        urls.append(f"{BASE}/series/KXFEDDECISION/markets/{enc}/candlesticks?start_ts={start}&end_ts={end}&period_interval=1440")
        urls.append(f"{BASE}/historical/markets/{enc}/candlesticks?start_ts={start}&end_ts={end}&period_interval=1440")
    for i, u in enumerate(urls):
        d = get(u)
        cs = d.get("candlesticks") if isinstance(d, dict) else None
        if cs:
            return cs, ("historical" if (source == "historical" and i == 0) or (source == "live" and i == 1) else "live"), u
        time.sleep(0.2)
    return [], None, urls[0]

def leg_price(c):
    """Daily candle -> price: traded close if present else YES bid/ask mid."""
    p = c.get("price") or {}
    close = p.get("close", p.get("close_dollars"))
    if close is not None:
        return float(close), "traded"
    bid = (c.get("yes_bid") or {}).get("close", (c.get("yes_bid") or {}).get("close_dollars"))
    ask = (c.get("yes_ask") or {}).get("close", (c.get("yes_ask") or {}).get("close_dollars"))
    if bid is not None and ask is not None:
        return (float(bid) + float(ask)) / 2, "mid"
    return None, "none"

out = {"meetings": {}, "legs": {}}
log = []
for ev in sorted(meetings):
    mt = meetings[ev]
    src = mt.get("source", "historical")
    out["meetings"][ev] = {"close": mt["close"], "legs": {}, "source": src}
    for suffix, ticker in sorted(mt["legs"].items()):
        cs, used, url = fetch_leg(ticker, mt["open"], mt["close"], src)
        fn = f"e2_{ticker}.json"
        json.dump({"ticker": ticker, "url": url, "candlesticks": cs},
                  open(os.path.join(OUT, fn), "w"))
        series = {}
        n_traded = n_mid = 0
        for c in cs:
            # candle covers the trading day ending at end_period_ts (04:00 UTC next day);
            # key by the UTC date of end_period_ts minus 1 day = trading day
            end = datetime.fromtimestamp(c["end_period_ts"], tz=timezone.utc).date()
            from datetime import timedelta
            day = (end - timedelta(days=1)).isoformat()
            price, kind = leg_price(c)
            if price is None:
                continue
            series[day] = price
            if kind == "traded":
                n_traded += 1
            else:
                n_mid += 1
        out["legs"][ticker] = {"meeting": ev, "suffix": suffix, "weight": W.get(suffix),
                               "endpoint": used, "n_candles": len(cs),
                               "n_prices": len(series), "n_traded": n_traded,
                               "n_mid": n_mid, "prices": series}
        out["meetings"][ev]["legs"][suffix] = ticker
        log.append(f"{ticker}: {len(cs)} candles, {len(series)} prices "
                   f"({n_traded} traded / {n_mid} mid) via {used}")
        print(log[-1], flush=True)
        time.sleep(0.05)

json.dump(out, open(os.path.join(ROUND, "e2_legs.json"), "w"), indent=1)
print(f"\nmeetings: {len(meetings)}, legs pulled: {len(out['legs'])}")
print("saved e2_legs.json")
