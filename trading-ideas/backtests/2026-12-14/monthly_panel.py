"""Monthly adjusted-close panel via Yahoo chart API (adjclose), cached in _work."""
import json, os, time, urllib.request
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.join(HERE, "_work")

def fetch_monthly(ticker):
    path = os.path.join(WORK, f"ym_{ticker}.csv")
    if os.path.exists(path):
        s = pd.read_csv(path, index_col=0)["adj"]
        s.index = pd.PeriodIndex(s.index, freq="M")
        return s
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
           f"?period1=946684800&period2=1798761600&interval=1mo&events=div,splits")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    data = json.loads(urllib.request.urlopen(req, timeout=60).read())
    r = data["chart"]["result"][0]
    ts = pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York")
    adj = r["indicators"]["adjclose"][0]["adjclose"]
    s = pd.Series(adj, index=ts.to_period("M")).dropna()
    s = s[~s.index.duplicated(keep="last")].sort_index()
    # drop current incomplete month
    s = s[s.index < pd.Period("2026-12", "M")]
    s.rename("adj").to_csv(path)
    print(ticker, len(s), s.index[0], s.index[-1])
    time.sleep(0.3)
    return s

def panel(tickers):
    return pd.DataFrame({t: fetch_monthly(t) for t in tickers})

def monthly_returns(tickers):
    p = panel(tickers)
    return p, p.pct_change()
