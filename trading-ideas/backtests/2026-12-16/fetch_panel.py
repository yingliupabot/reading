import yfinance as yf, pandas as pd
tickers="SPY QQQ IWM DIA EFA EEM TLT IEF SHY LQD HYG TIP GLD DBC VNQ XLK XLF XLE XLV XLY XLP XLI XLB XLU XHB XRT XBI XOP XME XHB EWJ EWG EWU EWA EWC EWZ EWW FXI INDA VWO VEA AGG BND BWX EMB JNK MUB PFF VNQ IYR USO UNG DBA DBO UUP FXE FXY ^VIX ^TNX".split()
tickers=sorted(set(tickers))
df=yf.download(tickers,start="2005-01-01",end="2026-12-16",auto_adjust=False,progress=False)
adj=df["Adj Close"].copy(); adj.columns=[str(c) for c in adj.columns]
adj.to_csv("_work/panel.csv")
print(adj.shape, adj.index[0], adj.index[-1])
for t in tickers:
    s=adj[t].dropna(); print(t, s.index[0].date() if len(s) else None, s.index[-1].date() if len(s) else None, len(s))
