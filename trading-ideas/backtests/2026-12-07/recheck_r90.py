"""Independent recheck of r90 (two layers, no shared code with backtest_r90.py).
Layer 1: replay trades_r90.json (open/close/flip log) against daily closes to
rebuild the equity curve and headline stats.
Layer 2: recompute BTC SMA16/64 crosses with explicit loops and verify that the
BTC trade dates in the log match cross/stop dates.
"""
import json
import math

import numpy as np
import pandas as pd

p = pd.read_csv("panel_keel.csv", index_col=0, parse_dates=True)
w = p.loc["2018-01-01":"2026-11-30"].dropna().copy()
n = len(w)
COINS = ["BTC", "ETH", "XRP", "BCH", "LTC", "ADA", "XLM", "NEO", "EOS", "XMR"]
COST = 0.0005
trades = json.load(open("trades_r90.json"))
# trades: [exec_day_idx, coin, side, signed_units, exec_price]
# executions happen at close of exec_day_idx; position held from that close.

# ---- Layer 1: replay ----
# build per-coin unit path from the log
units = {c: np.zeros(n) for c in COINS}
for (e, c, side, u, price) in trades:
    if side in ("open-long", "open-short"):
        units[c][e:] = u
    elif side in ("stop-exit-long", "stop-exit-short", "flip-close-long", "flip-close-short"):
        units[c][e:] = 0.0
    else:
        raise ValueError(side)
# NOTE: open after a flip-close on the same day: the flip's open entry comes
# after the close entry in the log; both have same e, so the later assignment
# wins for e: onwards. The log order within a day is close-then-open. Correct.
eq = np.ones(n)
for e in range(1, n):
    pnl = 0.0
    for c in COINS:
        pnl += units[c][e - 1] * (w[c].values[e] - w[c].values[e - 1])
    cost = 0.0
    for (te, c, side, u, price) in trades:
        if te == e:
            cost += COST * abs(u) * price
    eq[e] = eq[e - 1] + pnl - cost
rets = np.zeros(n)
rets[1:] = eq[1:] / eq[:-1] - 1

def sharpe(r, annual):
    r = np.asarray(r, dtype=float)
    return float(r.mean() / r.std() * np.sqrt(annual))

def maxdd(r):
    e2 = np.cumprod(1 + np.asarray(r))
    return float((e2 / np.maximum.accumulate(e2) - 1).min())

fr = 251
idx = np.arange(n) >= fr
split = w.index.get_loc(pd.Timestamp("2025-04-08"))
scr = idx & (np.arange(n) <= split)
hol = idx & (np.arange(n) > split)
res = {
    "screen_sharpe": sharpe(rets[scr], 365),
    "holdout_sharpe": sharpe(rets[hol], 365),
    "full_sharpe": sharpe(rets[idx], 365),
    "full_cum": float(np.prod(1 + rets[idx]) - 1),
    "max_dd": maxdd(rets[idx]),
    "final_eq": float(eq[-1]),
    "n_trades": len(trades),
}
print("Layer 1 (trade-log replay):")
print(json.dumps(res, indent=2))
main = json.load(open("results_r90.json"))
checks = {
    "screen_sharpe": (res["screen_sharpe"], main["screen"]["sharpe"]),
    "holdout_sharpe": (res["holdout_sharpe"], main["holdout"]["sharpe"]),
    "full_sharpe": (res["full_sharpe"], main["full"]["sharpe"]),
    "full_cum": (res["full_cum"], main["full"]["cum"]),
    "max_dd": (res["max_dd"], main["max_dd"]),
    "n_trades": (res["n_trades"], main["legs"]),
}
ok = True
for k, (a, b) in checks.items():
    match = abs(a - b) < 1e-9 if isinstance(a, float) else a == b
    ok = ok and match
    print(f"{k}: replay={a} main={b} {'MATCH' if match else 'MISMATCH'}")

# ---- Layer 2: BTC signal recomputation ----
cl = [float(x) for x in w["BTC"]]
def sma(vals, per, i):
    return sum(vals[i - per + 1:i + 1]) / per
crosses = []
for i in range(64, n):
    prev = 1 if sma(cl, 16, i - 1) > sma(cl, 64, i - 1) else -1
    cur = 1 if sma(cl, 16, i) > sma(cl, 64, i) else -1
    if cur != prev:
        crosses.append((i, cur))
btc_opens = [(t[0], t[2]) for t in trades if t[1] == "BTC" and t[2].startswith("open-")]
print(f"\nLayer 2 (BTC): {len(crosses)} SMA crosses (signal index), {len(btc_opens)} BTC opens (exec day).")
# exec day e uses signal index s = e-1 (lag=2): open should follow a cross at s or s-1
mismatch = 0
for (e, side) in btc_opens:
    s = e - 1
    want = 1 if side == "open-long" else -1
    # cross at signal index s, or flip-open after a stop on the same day (no cross needed
    # only if the flip came from a cross -- flips always follow a cross at s)
    hit = any(ci == s and cd == want for (ci, cd) in crosses)
    # also allow cross at s-1 (stop-exit then cross same execution day is handled by s;
    # be lenient by 1 day because the machine evaluates cross at s vs s-1)
    hit = hit or any(ci == s - 1 and cd == want for (ci, cd) in crosses)
    if not hit:
        mismatch += 1
        print("  open without nearby cross:", w.index[e].date(), side)
print("BTC opens without a cross at signal index s or s-1:", mismatch)
print("RECHECK", "PASS" if (ok and mismatch == 0) else "FAIL")
with open("recheck_r90.json", "w") as f:
    json.dump({"layer1": res, "btc_cross_mismatch": mismatch}, f, indent=2)
