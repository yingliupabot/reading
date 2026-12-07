"""2026-12-07-0445 claude：r102 Frog in the Pan（Da, Gurun & Warachka 2014）。规则见 PRE_REGISTER.md 追加段。
用法：python3 backtest_r102.py DATA [--longonly]
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import monthly_ls as M

LO = "--longonly" in sys.argv
K = "r102b-sp500-frog-in-the-pan-long" if LO else "r102-sp500-frog-in-the-pan"
P, inmem = M.load(D, "2005-06-01")
C, A = P["close"], P["adj_close"]
R = A.pct_change(fill_method=None)
mes = M.month_ends(C.index)
books = {}
for i, t in enumerate(mes):
    if t < pd.Timestamp("2006-12-01") or i < 12:
        continue
    a, b = mes[i - 12], mes[i - 1]
    pret = A.loc[b] / A.loc[a] - 1
    W = R.loc[(R.index > a) & (R.index <= b)]
    n = W.notna().sum()
    pos = (W > 0).sum() / n; neg = (W < 0).sum() / n
    ID = np.sign(pret) * (neg - pos)
    ok = inmem.loc[t] & (C.loc[t] >= 5) & pret.notna() & (n >= 200) & A.loc[t].notna()
    p, d = pret[ok], ID[ok]
    if len(p) < 100:
        continue
    q = p.rank(method="first", pct=True)
    win, los = d[q > 0.8], d[q <= 0.2]
    L = list(win[win.rank(method="first", pct=True) <= 0.5].index)
    S = list(los[los.rank(method="first", pct=True) <= 0.5].index)
    books[t] = (L, S)
r, trades, lx, diag = M.simulate(A, books, K, long_only=LO)
M.finish(K, r, trades, lx, diag, A)
