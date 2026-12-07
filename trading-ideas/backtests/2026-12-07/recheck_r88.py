"""Independent recheck of r88 (fresh implementation, no shared code with backtest_r88.py).
Recomputes the 6 atoms with explicit Python loops over raw close lists, rebuilds
positions with the same lag=2 timing, and compares headline stats.
"""
import json
import math

import pandas as pd

p = pd.read_csv("panel_r88.csv", index_col=0, parse_dates=True)
w = p.loc["2011-01-01":"2026-11-30"].dropna().copy()
n = len(w)
qqq = list(w["QQQ"])
spy = list(w["SPY"])
smh = list(w["SMH"])
soxl = list(w["SOXL"])
soxs = list(w["SOXS"])
gld = list(w["GLD"])
vix = list(w["VIX"])
ratio = [q / s for q, s in zip(qqq, spy)]

def mean(xs):
    return sum(xs) / len(xs)

score = []
for i in range(n):
    s = 0
    # a1: ratio > SMA50 of ratio
    if i >= 49:
        s += 1 if ratio[i] > mean(ratio[i - 49:i + 1]) else 0
    # a2: SOXL > SMA150
    if i >= 149:
        s += 1 if soxl[i] > mean(soxl[i - 149:i + 1]) else 0
    # a3: VIX < SMA20
    if i >= 19:
        s += 1 if vix[i] < mean(vix[i - 19:i + 1]) else 0
    # a4: stoch %K on closes < 80; <14 closes -> True; high==low -> True
    if i < 13:
        s += 1
    else:
        lo = min(qqq[i - 13:i + 1])
        hi = max(qqq[i - 13:i + 1])
        if hi == lo:
            s += 1
        elif 100.0 * (qqq[i] - lo) / (hi - lo) < 80.0:
            s += 1
    # a5: SMH close > close 63 days ago
    if i >= 63 and smh[i] > smh[i - 63]:
        s += 1
    # a6: QQQ SMA150 today > 10 days ago
    if i >= 159:
        sma_today = mean(qqq[i - 149:i + 1])
        sma_10ago = mean(qqq[i - 159:i - 9])
        if sma_today > sma_10ago:
            s += 1
    score.append(s)

def alloc(s):
    if s >= 5:
        return (1.0, 0.0, 0.0)
    if s <= 2:
        return (0.0, 0.2, 0.8)
    return (0.0, 0.0, 1.0)

def ret(a, b):
    return a / b - 1.0

W = [(0.0, 0.0, 0.0)] * n
for d in range(251, n):
    W[d] = alloc(score[d - 2])

net = []
spy_r = []
for d in range(n):
    if d == 0:
        net.append(0.0)
        spy_r.append(0.0)
        continue
    g = (W[d][0] * ret(soxl[d], soxl[d - 1]) + W[d][1] * ret(soxs[d], soxs[d - 1])
         + W[d][2] * ret(gld[d], gld[d - 1]))
    c = 0.0005 * sum(abs(W[d][k] - W[d - 1][k]) for k in range(3))
    net.append(g - c)
    spy_r.append(ret(spy[d], spy[d - 1]))

def sharpe(rs):
    m = sum(rs) / len(rs)
    sd = math.sqrt(sum((x - m) ** 2 for x in rs) / len(rs))
    return m / sd * math.sqrt(252)

def cum(rs):
    v = 1.0
    for x in rs:
        v *= 1 + x
    return v - 1

idx = list(range(251, n))
split = w.index.get_loc(pd.Timestamp("2023-12-01"))
scr = [d for d in idx if d <= split]
hol = [d for d in idx if d > split]
# bear days: SPY dd <= -20% within window
runmax = -1e18
bear = []
for d in range(n):
    runmax = max(runmax, spy[d])
    bear.append(spy[d] / runmax - 1 <= -0.20)
bear_idx = [d for d in idx if bear[d]]

res = {
    "n_ret": len(idx),
    "screen_sharpe": sharpe([net[d] for d in scr]),
    "screen_spy": sharpe([spy_r[d] for d in scr]),
    "holdout_sharpe": sharpe([net[d] for d in hol]),
    "holdout_spy": sharpe([spy_r[d] for d in hol]),
    "bear_sharpe": sharpe([net[d] for d in bear_idx]),
    "bear_spy": sharpe([spy_r[d] for d in bear_idx]),
    "full_sharpe": sharpe([net[d] for d in idx]),
    "full_spy": sharpe([spy_r[d] for d in idx]),
    "full_cum": cum([net[d] for d in idx]),
    "legs": sum(1 for d in idx for k in range(3) if abs(W[d][k] - W[d - 1][k]) > 1e-12),
    "switches": sum(1 for d in idx if any(abs(W[d][k] - W[d - 1][k]) > 1e-12 for k in range(3))),
}
print(json.dumps(res, indent=2))
with open("recheck_r88.json", "w") as f:
    json.dump(res, f, indent=2)

main = json.load(open("results_r88.json"))
checks = {
    "screen_sharpe": (res["screen_sharpe"], main["screen"]["sharpe"]),
    "holdout_sharpe": (res["holdout_sharpe"], main["holdout"]["sharpe"]),
    "bear_sharpe": (res["bear_sharpe"], main["bear"]["sharpe"]),
    "full_sharpe": (res["full_sharpe"], main["full"]["sharpe"]),
    "full_cum": (res["full_cum"], main["full"]["cum"]),
    "legs": (res["legs"], main["legs"]),
}
print("--- comparison (recheck vs main) ---")
ok = True
for k, (a, b) in checks.items():
    match = abs(a - b) < 1e-9 if isinstance(a, float) else a == b
    ok = ok and match
    print(f"{k}: recheck={a} main={b} {'MATCH' if match else 'MISMATCH'}")
print("RECHECK", "PASS" if ok else "FAIL")
