"""2026-12-06-0445 claude：r83 S&P 500 Tug of War（Akbas, Boehmer, Jiang & Koch 2022）。规则见 PRE_REGISTER.md。
用法：python3 backtest_r83.py DATA [--longonly]   （--longonly = 预注册的唯一抢救）
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import monthly_ls as M

LO = "--longonly" in sys.argv
K = "r83b-sp500-tug-of-war-long" if LO else "r83-sp500-tug-of-war"
P, inmem = M.load(D, "2005-06-01", cols=("open", "close", "adj_close"))
O, C, A = P["open"], P["close"], P["adj_close"]
fac = A / C
ao = O * fac
on = ao / A.shift(1) - 1
intra = C / O - 1
valid = O.notna() & (O > 0) & on.notna() & intra.notna() & (on.abs() <= 0.5)
nr_day = ((on > 0) & (intra < 0) & valid).astype(float)
g = [C.index.year, C.index.month]
NR = nr_day.groupby(g).sum()
NV = valid.astype(float).groupby(g).sum()
NR = NR.where(NV >= 15)
mes = M.month_ends(C.index)
NR.index = pd.DatetimeIndex(mes)
prev_mean = NR.shift(1).rolling(12, min_periods=10).mean()
AB = NR / prev_mean.where(prev_mean > 0)

books = {}
for t in mes:
    if t < pd.Timestamp("2006-12-01"):
        continue
    ok = inmem.loc[t] & (C.loc[t] >= 5) & AB.loc[t].notna()
    s = AB.loc[t][ok]
    if len(s) < 50:
        continue
    q = s.rank(method="first", pct=True)
    books[t] = (list(s.index[q > 0.9]), list(s.index[q <= 0.1]))
r, trades, lx, diag = M.simulate(A, books, K, long_only=LO)
diag["avg_universe"] = float(np.mean([len(a) + len(b) for a, b in books.values()]) * 5)
M.finish(K, r, trades, lx, diag, A)
