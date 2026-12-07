"""r88b rescue: same 6-atom vote, bull leg 100% SMH (1x) instead of SOXL (3x).
Atoms unchanged (atom 2 still SOXL>SMA150). Same window/split/lag/costs as r88."""
import json
import numpy as np
import pandas as pd
from backtest_r88 import compute_scores, alloc_from_score, sharpe, max_dd, seg_stats, COST

p = pd.read_csv("panel_r88.csv", index_col=0, parse_dates=True)
w = p.loc["2011-01-01":"2026-11-30"].dropna().copy()
n = len(w)
score = compute_scores(w)
assets = ["SMH", "SOXS", "GLD"]
rets = w[assets].pct_change().fillna(0.0).values
W = np.zeros((n, 3))
first_ret = 251
for d in range(first_ret, n):
    a = alloc_from_score(score[d - 2])  # lag=2, same as r88
    # alloc keys are SOXL/SOXS/GLD; map SOXL weight -> SMH weight
    W[d] = [a["SOXL"], a["SOXS"], a["GLD"]]
gross = (W * rets).sum(axis=1)
dW = np.abs(np.diff(W, axis=0)).sum(axis=1)
cost = np.zeros(n)
cost[1:] = COST * dW
net = gross - cost
spy_ret = w["SPY"].pct_change().fillna(0.0).values
idx = np.arange(n) >= first_ret
split = pd.Timestamp("2023-12-01")
scr = idx & (w.index <= split)
hol = idx & (w.index > split)
spy_close = w["SPY"].values
dd = spy_close / np.maximum.accumulate(spy_close) - 1
bear = idx & (dd <= -0.20)
legs_per_day = (np.abs(np.diff(W, axis=0)) > 1e-12).sum(axis=1)
legs = int(legs_per_day[first_ret - 1:].sum())
switches = int((legs_per_day[first_ret - 1:] > 0).sum())
out = {
    "window": "2011-01-01->2026-11-30",
    "switches": switches, "legs": legs,
    "screen": seg_stats(net, spy_ret, scr),
    "holdout": seg_stats(net, spy_ret, hol),
    "full": seg_stats(net, spy_ret, idx),
    "bear": seg_stats(net, spy_ret, bear),
    "max_dd": max_dd(net[idx]), "max_dd_spy": max_dd(spy_ret[idx]),
}
print(json.dumps(out, indent=2))
print("screen pass:", out["screen"]["sharpe"] >= out["screen"]["gate"],
      "| holdout pass:", out["holdout"]["sharpe"] >= out["holdout"]["gate"],
      "| bear pass:", out["bear"]["sharpe"] >= out["bear"]["spy_sharpe"])
with open("results_r88b.json", "w") as f:
    json.dump(out, f, indent=2, default=str)
