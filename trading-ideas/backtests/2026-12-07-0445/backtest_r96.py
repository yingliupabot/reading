"""2026-12-07-0445 claude：r96 S&P 500 低波动十分位多头（Blitz & van Vliet 2007）。规则见 PRE_REGISTER.md。不抢救。
用法：python3 backtest_r96.py DATA
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import monthly_ls as M

K = "r96-sp500-low-volatility-decile"
P, inmem = M.load(D, "2003-06-01")
C, A = P["close"], P["adj_close"]
wk = A.resample("W-FRI").last().pct_change(fill_method=None)
vol = wk.rolling(156, min_periods=104).std()
books = {}; nl = []
for t in M.month_ends(C.index):
    if t < pd.Timestamp("2006-12-01"):
        continue
    v = vol.loc[:t].iloc[-1]  # 截至 t 的最后一个完整周（W-FRI 标签 ≤ t）
    if vol.loc[:t].index[-1] > t:
        raise SystemExit("lookahead")
    ok = inmem.loc[t] & (C.loc[t] >= 5) & v.reindex(C.columns).notna()
    s = v.reindex(C.columns)[ok]
    q = s.rank(method="first", pct=True)
    L = list(s.index[q <= 0.1]); nl.append(len(L))
    if len(L) >= 20:
        books[t] = (L, [])
r, trades, lx, diag = M.simulate(A, books, K, long_only=True)
diag["avg_names_check"] = float(np.mean(nl))
M.finish(K, r, trades, lx, diag, A)
