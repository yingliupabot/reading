"""Download Binance spot daily klines for Keel trend-acceleration majors (2017-08 -> 2026-12)."""
import json, time, urllib.request

SYMBOLS = ["BTCUSDT", "ETHUSDT", "XRPUSDT", "BCHUSDT", "LTCUSDT", "ADAUSDT",
           "XLMUSDT", "NEOUSDT", "EOSUSDT", "XMRUSDT"]
BASE = "https://api.binance.com/api/v3/klines"

def fetch(symbol):
    out = []
    start = int(time.mktime(time.strptime("2017-08-01", "%Y-%m-%d"))) * 1000
    while True:
        url = f"{BASE}?symbol={symbol}&interval=1d&limit=1000&startTime={start}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.load(r)
        except Exception as e:
            print(symbol, "ERROR", e)
            return None
        if not data:
            break
        out.extend(data)
        last = data[-1][0]
        if len(data) < 1000:
            break
        start = last + 86400000
        time.sleep(0.2)
    return out

import pandas as pd
for s in SYMBOLS:
    kl = fetch(s)
    if kl is None:
        print(s, "FAILED")
        continue
    df = pd.DataFrame(kl, columns=["ot","o","h","l","c","v","ct","qv","n","tb","tq","ig"])
    df["date"] = pd.to_datetime(df["ot"], unit="ms").dt.date
    df = df[["date","c"]].rename(columns={"c": s.replace("USDT","")})
    df.to_csv(f"binance_{s.replace('USDT','')}_daily.csv", index=False)
    print(s, "rows:", len(df), "first:", df["date"].iloc[0], "last:", df["date"].iloc[-1])
    time.sleep(0.3)
