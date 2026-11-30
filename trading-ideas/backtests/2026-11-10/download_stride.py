import yfinance as yf, pandas as pd
for t in ["SPY","EFA","IEF","TLT","GLD","SLV","DBC","UUP"]:
    d = yf.download(t, start="2005-01-01", end="2026-11-10", auto_adjust=False, progress=False)
    if d is None or d.empty:
        print(t, "EMPTY"); continue
    d = d[["Open","High","Low","Close","Adj Close"]]
    d.columns = ["Open","High","Low","Close","AdjClose"]
    d.to_csv(f"{t}_ohlc.csv")
    print(t, len(d), d.index.min().date(), "->", d.index.max().date())
