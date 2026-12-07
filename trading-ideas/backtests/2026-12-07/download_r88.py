"""Download daily Adj Close for r88 K-of-N SOXL leg (2010-06-01 -> 2026-12-04)."""
import yfinance as yf
import pandas as pd

TICKERS = ["SOXL", "SOXS", "QQQ", "SPY", "SMH", "GLD", "^VIX"]
df = yf.download(TICKERS, start="2010-06-01", end="2026-12-05", auto_adjust=False, progress=False)
adj = df["Adj Close"].copy()
adj.columns = [c.replace("^", "") for c in adj.columns]
adj.to_csv("panel_r88.csv")
for t in TICKERS:
    s = adj[t.replace("^", "")].dropna()
    print(t, "rows:", len(s), "first:", s.index[0].date(), "last:", s.index[-1].date())
print("panel shape:", adj.shape)
print("nulls per col:\n", adj.isna().sum())
