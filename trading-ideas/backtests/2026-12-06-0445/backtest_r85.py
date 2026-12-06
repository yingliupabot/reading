"""2026-12-06-0445 claude：r85 S&P 500 Trend Factor（Han, Zhou & Zhu 2016）。规则见 PRE_REGISTER.md。
用法：python3 backtest_r85.py DATA [--longonly]   （--longonly = 预注册的唯一抢救）
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import monthly_ls as M

LO = "--longonly" in sys.argv
K = "r85b-sp500-trend-factor-long" if LO else "r85-sp500-trend-factor"
LAGS = [3, 5, 10, 20, 50, 100, 200, 400, 600, 800, 1000]
P, inmem = M.load(D, "2000-01-01")
C, A = P["close"], P["adj_close"]
mes = [d for d in M.month_ends(C.index) if d >= pd.Timestamp("2004-01-01")]
pos = {d: i for i, d in enumerate(C.index)}
Av = A.values
csum = np.nancumsum(np.nan_to_num(Av), axis=0); cnt = np.cumsum(~np.isnan(Av), axis=0)

def feats(t):
    i = pos[t]; px = Av[i]
    out = []
    for L in LAGS:
        s = csum[i] - (csum[i - L] if i - L >= 0 else 0); n = cnt[i] - (cnt[i - L] if i - L >= 0 else 0)
        ma = np.where(n == L, s / np.maximum(n, 1), np.nan)
        out.append(ma / px)
    return pd.DataFrame(np.column_stack(out), index=A.columns, columns=LAGS)

def wins(X):
    lo, hi = X.quantile(0.01), X.quantile(0.99)
    return X.clip(lo, hi, axis=1)

F, U = {}, {}
for t in mes:
    X = feats(t)
    ok = inmem.loc[t] & (C.loc[t] >= 5) & X.notna().all(axis=1)
    U[t] = X[ok]
betas = {}
for a, b in zip(mes[:-1], mes[1:]):
    X = wins(U[a]); y = (A.loc[b, X.index] / A.loc[a, X.index] - 1)
    m = y.notna(); X, y = X[m], y[m]
    if len(y) < 100:
        continue
    Z = np.column_stack([np.ones(len(X)), X.values])
    coef, *_ = np.linalg.lstsq(Z, y.values, rcond=None)
    betas[b] = coef[1:]          # 月 b 已实现时可用（b 月末才知道）
bdates = sorted(betas)
books = {}; nb = []
for t in mes:
    if t < pd.Timestamp("2006-12-01"):
        continue
    past = [d for d in bdates if d <= t][-12:]
    if len(past) < 12:
        continue
    bbar = np.mean([betas[d] for d in past], axis=0)
    X = wins(U[t])
    er = pd.Series(X.values @ bbar, index=X.index)
    nb.append(len(er))
    q = er.rank(method="first", pct=True)
    books[t] = (list(er.index[q > 0.8]), list(er.index[q <= 0.2]))
r, trades, lx, diag = M.simulate(A, books, K, long_only=LO)
diag["avg_universe"] = float(np.mean(nb)); diag["first_book"] = str(min(books))
M.finish(K, r, trades, lx, diag, A)
