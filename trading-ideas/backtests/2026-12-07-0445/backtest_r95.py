"""2026-12-07-0445 claude：r95 S&P 500 股息月溢价（Hartzmark & Solomon 2013）。规则见 PRE_REGISTER.md。
用法：python3 backtest_r95.py DATA [--longonly]   （--longonly = 预注册的唯一抢救）
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import monthly_ls as M

LO = "--longonly" in sys.argv
K = "r95b-sp500-dividend-month-premium-long" if LO else "r95-sp500-dividend-month-premium"
P, inmem = M.load(D, "2005-06-01")
C, A = P["close"], P["adj_close"]
dv = pd.read_parquet(os.path.join(D, "sp", "prices.parquet"), columns=["date", "ticker", "dividends"])
dv = dv[(dv.date >= "2005-06-01") & (dv.dividends > 0)]
dv["ym"] = dv.date.dt.year * 12 + dv.date.dt.month - 1
exm = dv.groupby("ticker").ym.apply(set).to_dict()  # 每只股票的除息月集合
books = {}; nl = []; ns = []
for t in M.month_ends(C.index):
    if t < pd.Timestamp("2006-12-01"):
        continue
    m = t.year * 12 + t.month  # 持有月（t 所在月 + 1）的编号
    ok = inmem.loc[t] & (C.loc[t] >= 5)
    L, S = [], []
    for tk in ok.index[ok]:
        s = exm.get(tk)
        if not s:
            continue
        payer = any((m - k) in s for k in range(1, 13))
        if not payer:
            continue
        if any((m - k) in s for k in (3, 6, 9, 12)):
            L.append(tk)
        else:
            S.append(tk)
    nl.append(len(L)); ns.append(len(S))
    if len(L) >= 20 and len(S) >= 20:
        books[t] = (L, S)
r, trades, lx, diag = M.simulate(A, books, K, long_only=LO)
diag["avg_predicted_payers"] = float(np.mean(nl)); diag["avg_nonpredicted_payers"] = float(np.mean(ns))
M.finish(K, r, trades, lx, diag, A)
