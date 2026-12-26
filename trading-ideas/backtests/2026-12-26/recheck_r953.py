"""Independent recheck r953: no judge_bt/gate imports. Next-close fill, 0.685bps, alpha t vs QQQ (NW)."""
import numpy as np, pandas as pd
import yahoo_fetch
df = yahoo_fetch.fetch("SPY"); q = yahoo_fetch.fetch("QQQ")["Close"]
df = df[(df.index >= "2005-06-01") & (df.index < "2026-12-26")]
ibs = (df.Close - df.Low) / (df.High - df.Low)
d = df.Close.diff()
rsi = 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=.5, adjust=False).mean() /
                   (-d.clip(upper=0)).ewm(alpha=.5, adjust=False).mean())
entry = (df.Close > df.Close.rolling(200).mean()) & ((ibs < .25) | (rsi < 15))
pos, hold, out = 0, 0, []
for i in range(len(df)):
    if pos == 0 and bool(entry.iloc[i]): pos, hold = 1, 0
    elif pos == 1:
        hold += 1
        if df.Close.iloc[i] > df.High.iloc[i-1] or hold >= 7: pos = 0
    out.append(pos)
w = pd.Series(out, index=df.index, dtype=float)
# next-close fill: position decided at close t earns return t+1->t+2 approx via shift(1) on weights vs returns
ret = df.Close.pct_change().fillna(0)
strat = w.shift(2).fillna(0) * ret - w.diff().abs().fillna(0).shift(2).fillna(0) * 0.685e-4
cash = (1 - w.shift(2).fillna(0))
idx = strat.index[strat.index >= "2006-01-03"]
y = strat[idx].values; x = q.reindex(idx).pct_change().fillna(0).values
X = np.column_stack([np.ones(len(y)), x])
beta, *_ = np.linalg.lstsq(X, y, rcond=None)
resid = y - X @ beta
T = len(y); L = int(np.floor(4 * (T / 100) ** (2 / 9)))
XtX_inv = np.linalg.inv(X.T @ X)
S = (X * resid[:, None]).T @ (X * resid[:, None])
for lag in range(1, L + 1):
    G = (X[lag:] * resid[lag:, None]).T @ (X[:-lag] * resid[:-lag, None])
    S += (1 - lag / (L + 1)) * (G + G.T)
cov = XtX_inv @ S @ XtX_inv
print(f"recheck r953 alpha_ann={beta[0]*252:.4f} t_NW={beta[0]/np.sqrt(cov[0,0]):.3f} beta={beta[1]:.3f} n={T}")
print("judge reported t=0.9985 (min across benchmarks, late fill); this is QQQ-only next-close approx")
