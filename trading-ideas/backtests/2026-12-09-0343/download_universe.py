"""Download Night Shift proxy universe: current S&P 500 + Nasdaq-100 constituents.
Saves _work/universe_r118.npz (open/high/low/close/adjclose/volume, float32)
plus QQQ/SPY daily. Chunked yfinance with retries (Yahoo 429s seen before)."""
import os, time
import numpy as np
import pandas as pd
import yfinance as yf

W = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_work")
os.makedirs(W, exist_ok=True)

import io
import requests

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"}

def get_tickers():
    sp_html = requests.get("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
                           headers=UA, timeout=60).text
    sp = pd.read_html(io.StringIO(sp_html), header=0)[0]["Symbol"].tolist()
    nq_html = requests.get("https://en.wikipedia.org/wiki/NASDAQ-100",
                           headers=UA, timeout=60).text
    nq = pd.read_html(io.StringIO(nq_html), header=0)
    # find the table with a Ticker/Symbol column
    nq_t = None
    for t in nq:
        cols = [str(c) for c in t.columns]
        if any("Ticker" in c or "Symbol" in c for c in cols):
            key = [c for c in t.columns if "Ticker" in str(c) or "Symbol" in str(c)][0]
            nq_t = t[key].tolist()
            break
    tickers = sorted(set(sp) | set(nq_t or []))
    tickers = [t.strip().replace(".", "-") for t in tickers]
    print("S&P500:", len(sp), "Nasdaq100:", len(nq_t or []), "unique:", len(tickers))
    return tickers

def dl_chunk(tickers, tries=4):
    for a in range(tries):
        try:
            df = yf.download(tickers, start="2006-01-01", end="2026-12-09",
                             auto_adjust=False, progress=False, threads=True)
            return df
        except Exception as e:
            print("chunk fail attempt", a, repr(e)[:200]); time.sleep(10 * (a + 1))
    raise RuntimeError("chunk failed after retries: %s..." % tickers[:3])

def main():
    tickers = get_tickers()
    chunks = [tickers[i:i + 100] for i in range(0, len(tickers), 100)]
    frames = {}
    for ci, ch in enumerate(chunks):
        print("chunk %d/%d (%d tickers)..." % (ci + 1, len(chunks), len(ch)))
        df = dl_chunk(ch)
        frames[ci] = df
        time.sleep(2)
    # combine: build per-field panels
    fields = ["Open", "High", "Low", "Close", "Adj Close", "Volume"]
    all_dates = None
    per_ticker = {}
    for ci, df in frames.items():
        # yfinance multi-ticker: columns MultiIndex (field, ticker); single ticker: flat
        if isinstance(df.columns, pd.MultiIndex):
            for f in fields:
                sub = df[f]
                for t in sub.columns:
                    per_ticker.setdefault(str(t), {})[f] = sub[t]
        else:
            t = chunks[ci][0]
            for f in fields:
                per_ticker.setdefault(t, {})[f] = df[f]
    # union of dates
    dates = sorted(set().union(*[set(v["Close"].dropna().index) for v in per_ticker.values() if "Close" in v]))
    dates = pd.DatetimeIndex(dates)
    print("union dates:", len(dates), dates[0].date(), "->", dates[-1].date())
    keep = []
    arrs = {f: [] for f in fields}
    for t in tickers:
        d = per_ticker.get(t)
        if d is None or "Close" not in d:
            continue
        c = d["Close"].reindex(dates)
        if c.notna().sum() < 500:
            continue
        keep.append(t)
        for f in fields:
            s = d[f].reindex(dates).astype("float32")
            arrs[f].append(s.values)
    print("kept tickers:", len(keep))
    out = {"tickers": np.array(keep), "dates": np.array([d.strftime("%Y-%m-%d") for d in dates])}
    for f in fields:
        out[f.lower().replace(" ", "")] = np.vstack(arrs[f]).astype("float32")
    np.savez_compressed(os.path.join(W, "universe_r118.npz"), **out)
    print("saved universe_r118.npz", {k: (v.shape if hasattr(v, "shape") else len(v)) for k, v in out.items()})
    # QQQ / SPY daily for gate + baseline
    px = yf.download(["QQQ", "SPY"], start="2006-01-01", end="2026-12-09",
                     auto_adjust=False, progress=False)
    px["Adj Close"].to_csv(os.path.join(W, "panel_qqq_spy_2006.csv"))
    print("QQQ/SPY rows:", len(px), px.index[0].date(), "->", px.index[-1].date())

if __name__ == "__main__":
    main()
