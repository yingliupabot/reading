"""2026-12-06-0445 claude：r84 S&P 500 均线距离 MRAT（Avramov, Kaplanski & Subrahmanyam 2021）。规则见 PRE_REGISTER.md。
用法：python3 backtest_r84.py DATA [--longonly]   （--longonly = 预注册的唯一抢救）
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import monthly_ls as M

LO = "--longonly" in sys.argv
K = "r84b-sp500-moving-average-distance-long" if LO else "r84-sp500-moving-average-distance"
P, inmem = M.load(D, "2005-06-01")
C, A = P["close"], P["adj_close"]
ma21 = A.rolling(21, min_periods=21).mean()
ma200 = A.rolling(200, min_periods=200).mean()
MRAT = ma21 / ma200
books = {}; kept = []
for t in M.month_ends(C.index):
    if t < pd.Timestamp("2006-12-01"):
        continue
    ok = inmem.loc[t] & (C.loc[t] >= 5) & MRAT.loc[t].notna()
    s = MRAT.loc[t][ok]
    s = s[(s - 1).abs() >= s.std()]
    kept.append(len(s))
    if len(s) < 50:
        continue
    q = s.rank(method="first", pct=True)
    books[t] = (list(s.index[q > 0.9]), list(s.index[q <= 0.1]))
r, trades, lx, diag = M.simulate(A, books, K, long_only=LO)
diag["avg_after_sigma_filter"] = float(np.mean(kept))
M.finish(K, r, trades, lx, diag, A)
