"""Download Binance spot daily closes for r89/r90 (Keel crypto majors, 2017-08 -> 2026-12).
Yahoo Finance -USD tickers (CoinMarketCap-derived closes). Produces panel_keel.csv.
Binance REST was tried first (download_keel.py) and returns HTTP 451 from this host.
"""
import yfinance as yf

TICKERS = ["BTC-USD", "ETH-USD", "XRP-USD", "BCH-USD", "LTC-USD", "ADA-USD",
           "XLM-USD", "NEO-USD", "EOS-USD", "XMR-USD"]

if __name__ == "__main__":
    df = yf.download(TICKERS, start="2017-08-01", end="2026-12-05",
                     auto_adjust=False, progress=False)
    adj = df["Adj Close"].copy()
    adj.columns = [c.replace("-USD", "") for c in adj.columns]
    adj.to_csv("panel_keel.csv")
    for c in adj.columns:
        s = adj[c].dropna()
        print(c, "rows:", len(s), "first:", s.index[0].date(), "last:", s.index[-1].date())
    print("shape:", adj.shape)
