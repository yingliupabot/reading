"""2026-12-07-0445 claude：r100 预测派息 + 最近加息（Hartzmark & Solomon 2013 Table IX）。规则见 PRE_REGISTER.md 追加段。
用法：python3 backtest_r100.py DATA [--longonly]
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import monthly_ls as M

LO = "--longonly" in sys.argv
K = "r100b-sp500-dividend-increase-month-long" if LO else "r100-sp500-dividend-increase-month"
P, inmem = M.load(D, "2005-06-01")
C, A = P["close"], P["adj_close"]
dv = pd.read_parquet(os.path.join(D, "sp", "prices.parquet"), columns=["date", "ticker", "dividends"])
dv = dv[(dv.date >= "2004-06-01") & (dv.dividends > 0)].sort_values(["ticker", "date"])
dv["ym"] = dv.date.dt.year * 12 + dv.date.dt.month - 1
G = {tk: g for tk, g in dv.groupby("ticker")}
books = {}; nl = []
for t in M.month_ends(C.index):
    if t < pd.Timestamp("2006-12-01"):
        continue
    m = t.year * 12 + t.month
    ok = inmem.loc[t] & (C.loc[t] >= 5)
    L, S = [], []
    for tk in ok.index[ok]:
        g = G.get(tk)
        if g is None:
            continue
        g = g[g.date <= t]
        s = set(g.ym)
        if not any((m - k) in s for k in range(1, 13)):
            continue
        if any((m - k) in s for k in (3, 6, 9, 12)):
            if len(g) >= 2 and g.dividends.iloc[-1] > g.dividends.iloc[-2] * 1.0001:
                L.append(tk)
        else:
            S.append(tk)
    nl.append(len(L))
    if len(L) >= 20 and len(S) >= 20:
        books[t] = (L, S)
r, trades, lx, diag = M.simulate(A, books, K, long_only=LO)
diag["avg_increase_names"] = float(np.mean(nl))
M.finish(K, r, trades, lx, diag, A)
