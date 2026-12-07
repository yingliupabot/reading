"""2026-12-07-0445 claude：r101 下行 beta（Ang, Chen & Xing 2006）。规则见 PRE_REGISTER.md 追加段。
用法：python3 backtest_r101.py DATA [--longonly]
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import monthly_ls as M

LO = "--longonly" in sys.argv
K = "r101b-sp500-downside-beta-long" if LO else "r101-sp500-downside-beta"
P, inmem = M.load(D, "2005-06-01")
C, A = P["close"], P["adj_close"]
R = A.pct_change(fill_method=None)
books = {}
for t in M.month_ends(C.index):
    if t < pd.Timestamp("2006-12-01"):
        continue
    W = R.loc[:t].iloc[-252:]
    mk = W["SPY"]
    dn = mk < mk.mean()
    Wd = W[dn]; md = Wd["SPY"]
    ok = inmem.loc[t] & (C.loc[t] >= 5) & (W.notna().sum() >= 200)
    X = Wd.loc[:, ok]
    cov = (X.sub(X.mean())).mul(md - md.mean(), axis=0).mean()
    beta = cov / md.var(ddof=0)
    beta = beta[X.notna().sum() >= 0.7 * len(md)].dropna()
    if len(beta) < 50:
        continue
    q = beta.rank(method="first", pct=True)
    books[t] = (list(beta.index[q > 0.9]), list(beta.index[q <= 0.1]))
r, trades, lx, diag = M.simulate(A, books, K, long_only=LO)
M.finish(K, r, trades, lx, diag, A)
