"""Download Yahoo adj-close daily prices for r69 (9 sector ETFs + SPY)."""
import requests, json, os, datetime
BASE = os.path.dirname(os.path.abspath(__file__))
TICKERS = ["XLB","XLE","XLF","XLI","XLK","XLP","XLU","XLV","XLY","SPY"]
P1 = 1136092800  # 2006-01-01
P2 = int(datetime.datetime(2026,12,3,23,59,59, tzinfo=datetime.timezone.utc).timestamp())
HDR = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"}
for t in TICKERS:
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{t}"
           f"?period1={P1}&period2={P2}&interval=1d&events=div%7Csplit")
    r = requests.get(url, headers=HDR, timeout=60)
    r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    ts = res["timestamp"]
    adj = res["indicators"]["adjclose"][0]["adjclose"]
    rows = [(datetime.datetime.fromtimestamp(x, datetime.timezone.utc).date().isoformat(), a)
            for x, a in zip(ts, adj) if a is not None]
    with open(os.path.join(BASE, f"{t}_daily.csv"), "w") as f:
        f.write("Date,Adj Close\n")
        for d, a in rows:
            f.write(f"{d},{a}\n")
    print(f"{t}: {len(rows)} rows  first={rows[0]}  last={rows[-1]}")
print("OK")
