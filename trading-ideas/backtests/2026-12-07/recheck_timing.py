"""Timing adjudication for r88 replication.
Variant P: warmup pre-filled from pre-window history (Lean SetWarmUp semantics:
indicators warm from data BEFORE start date), trading from window start,
lag=2 (score[t-1] -> position from close t -> return day t+1).
Compare Sharpe/CAGR/MaxDD/orders vs published (2.008 / 129.04% / -31.9% / 1025).
"""
import numpy as np
import pandas as pd
from backtest_r88 import compute_scores, alloc_from_score, sharpe, max_dd, COST

p = pd.read_csv("panel_r88.csv", index_col=0, parse_dates=True)

# extended frame: 400 calendar days before window start, for indicator warmup
ext = p.loc["2019-01-01":"2026-05-29"].dropna().copy()
score = compute_scores(ext)
win_start = pd.Timestamp("2020-06-01")
idx0 = ext.index.get_loc(win_start)
n = len(ext)
assets = ["SOXL", "SOXS", "GLD"]
rets = ext[assets].pct_change().fillna(0.0).values
W = np.zeros((n, 3))
# first trade at close of win_start (index idx0): position held from idx0,
# return accrues day idx0+1; score used = score[idx0-1] (closes through prior day)
for d in range(idx0 + 1, n):
    a = alloc_from_score(score[d - 2])
    W[d] = [a["SOXL"], a["SOXS"], a["GLD"]]
gross = (W * rets).sum(axis=1)
dW = np.abs(np.diff(W, axis=0)).sum(axis=1)
cost = np.zeros(n)
cost[1:] = COST * dW
net = gross - cost
sl = slice(idx0 + 1, None)
spy_ret = ext["SPY"].pct_change().fillna(0.0).values
print("Variant P (prefill warmup, lag=2, trade from 2020-06-01):")
print(" return days:", int((n - idx0 - 1)), "first:", ext.index[idx0 + 1].date())
print(" Sharpe:", round(sharpe(net[sl]), 4), " SPY Sharpe:", round(sharpe(spy_ret[sl]), 4))
print(" cum:", round(float(np.prod(1 + net[sl]) - 1), 4),
      " CAGR:", round(float(np.prod(1 + net[sl]) ** (252 / (n - idx0 - 1)) - 1), 4))
print(" MaxDD:", round(max_dd(net[sl]), 4))
legs = int(((np.abs(np.diff(W, axis=0)) > 1e-12).sum(axis=1))[idx0 + 1:].sum())
print(" legs:", legs)
print("published: Sharpe 2.008, CAGR 129.04%, cum +14293%, MaxDD -31.9%, orders 1025")
