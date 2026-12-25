"""Yahoo chart API fetcher (no yfinance on this box). Adj OHLC via adjclose/close factor."""
import json, os, time
import pandas as pd, requests
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "_work"); os.makedirs(WORK, exist_ok=True)
HDR = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"}

def fetch(ticker, start="2005-01-01"):
    safe = ticker.replace("/", "_").replace("^", "IDX_").replace("=", "_")
    path = os.path.join(WORK, f"yahoo_{safe}.csv")
    if os.path.exists(path):
        df = pd.read_csv(path, index_col=0, parse_dates=True)
        print(ticker, "cache", df.shape, df.index[0].date(), df.index[-1].date())
        return df
    p1 = int(pd.Timestamp(start).timestamp()); p2 = int(time.time()) + 86400
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
           f"?period1={p1}&period2={p2}&interval=1d&events=div,split")
    r = requests.get(url, headers=HDR, timeout=60); r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    ts = pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
    q = res["indicators"]["quote"][0]
    adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose")
    df = pd.DataFrame({"Open": q["open"], "High": q["high"], "Low": q["low"],
                       "Close": q["close"], "Volume": q.get("volume")}, index=ts)
    if adj is not None:
        f = pd.Series(adj, index=ts) / df["Close"]
        for col in ("Open", "High", "Low"):
            df[col] = df[col] * f
        df["Close"] = pd.Series(adj, index=ts)
    df = df[~df.index.duplicated(keep="last")].dropna(subset=["Close"])
    df.to_csv(path)
    print(ticker, "fetched", df.shape, df.index[0].date(), df.index[-1].date())
    return df

def panel(tickers, start="2005-01-01"):
    cols = {}
    for t in tickers:
        cols[t] = fetch(t, start)["Close"]
    return pd.DataFrame(cols)
