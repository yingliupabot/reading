import yfinance as yf
tickers = ["SHY","IEF","UUP","GLD","USO","SPY","EFA","QQQ","EEM","IWM","VGK","EWJ","VNQ","DBC","HYG","LQD","TLT","SHV","SCZ","TIP","ACWI","BWX","IYR","BIL","VTI","AGG","VXF"]
for t in tickers:
    try:
        d = yf.download(t, start="2006-01-01", end="2026-11-14", auto_adjust=False, progress=False)
        if d is None or d.empty:
            print(t, "EMPTY"); continue
        col = "Adj Close" if "Adj Close" in d.columns else "Close"
        s = d[col]
        if hasattr(s, "columns"): s = s.iloc[:,0]
        s = s.dropna()
        s.to_csv(f"{t}_daily.csv", header=["Adj Close"])
        print(t, len(s), s.index.min().date(), "->", s.index.max().date())
    except Exception as e:
        print(t, "ERROR", repr(e)[:200])
