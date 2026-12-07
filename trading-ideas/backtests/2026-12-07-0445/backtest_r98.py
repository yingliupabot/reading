"""2026-12-07-0445 claude：r98 S&P 500 中期动量 12–7（Novy-Marx 2012）。规则见 PRE_REGISTER.md 追加段。
用法：python3 backtest_r98.py DATA [--longonly]
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import monthly_ls as M

LO = "--longonly" in sys.argv
K = "r98b-sp500-intermediate-momentum-long" if LO else "r98-sp500-intermediate-momentum"
P, inmem = M.load(D, "2005-06-01")
C, A = P["close"], P["adj_close"]
mes = M.month_ends(C.index)
books = {}
for i, t in enumerate(mes):
    if t < pd.Timestamp("2006-12-01") or i < 12:
        continue
    p7, p12 = A.loc[mes[i - 6]], A.loc[mes[i - 12]]   # t−6 月末 = 第 7 个月初；t−12 月末
    sig = p7 / p12 - 1
    ok = inmem.loc[t] & (C.loc[t] >= 5) & sig.notna() & A.loc[t].notna()
    s = sig[ok]
    if len(s) < 50:
        continue
    q = s.rank(method="first", pct=True)
    books[t] = (list(s.index[q > 0.9]), list(s.index[q <= 0.1]))
r, trades, lx, diag = M.simulate(A, books, K, long_only=LO)
M.finish(K, r, trades, lx, diag, A)
