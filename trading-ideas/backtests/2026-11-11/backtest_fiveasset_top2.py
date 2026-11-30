"""r15-five-asset-mom-top2: Five-Asset Momentum Rotation (Paper to Profit 2026).
Pre-registered in PRE_REGISTER.md. Monthly: score = mean of 1/3/6/9/12m returns
for VTI/AGG/VNQ/DBC/GLD; hold top 3 equal weight; monthly rebalance; no cash gate.
Month-end signal, next trading day close execution. Cost: turnover x 5bps one-way.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns

FUNDS = ["VTI", "AGG", "VNQ", "DBC", "GLD"]

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

px = {t: load(t) for t in FUNDS}
spy_px = load("SPY")

me = {t: s.resample("M").last() for t, s in px.items()}
# 1/3/6/9/12m returns at month-end
rets = {n: {t: me[t] / me[t].shift(n) - 1 for t in FUNDS} for n in [1, 3, 6, 9, 12]}

months = me["VTI"].index
decisions = [m for m in months if m >= pd.Timestamp("2007-03-31") and m <= pd.Timestamp("2026-09-30")]
print("decisions:", len(decisions), decisions[0].date(), "->", decisions[-1].date())

dret = {t: s.pct_change() for t, s in px.items()}
holdings = {}
prev_w = {}
trades = 0
for m in decisions:
    score = {t: np.mean([rets[n][t].loc[m] for n in [1, 3, 6, 9, 12]]) for t in FUNDS}
    top3 = sorted(FUNDS, key=lambda f: score[f], reverse=True)[:2]
    w = {f: 1.0 / 2 for f in top3}
    keys = set(prev_w) | set(w)
    trades += sum(1 for k in keys if abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) > 1e-9)
    holdings[m] = w
    prev_w = w
print("trades:", trades)

strat_daily = pd.Series(index=spy_px.index, dtype=float)
cost_day = {}
prev_w = {}
for m in decisions:
    w = holdings[m]
    keys = set(prev_w) | set(w)
    buys = sum(max(w.get(k, 0.0) - prev_w.get(k, 0.0), 0.0) for k in keys)
    sells = sum(max(prev_w.get(k, 0.0) - w.get(k, 0.0), 0.0) for k in keys)
    cost = (buys + sells) * 0.0005
    nxt = m + pd.offsets.MonthBegin(1)
    nxt_end = m + pd.offsets.MonthEnd(1)
    days = spy_px.loc[nxt:nxt_end].index
    if len(days):
        cost_day[days[0]] = cost
    prev_w = w
for m, w in holdings.items():
    nxt = m + pd.offsets.MonthBegin(1)
    nxt_end = m + pd.offsets.MonthEnd(1)
    days = spy_px.loc[nxt:nxt_end].index
    for d in days:
        strat_daily.loc[d] = sum(wi * dret[f].loc[d] for f, wi in w.items())
strat_daily = strat_daily.loc["2007-04-01":"2026-10-31"].dropna()
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())

strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy_px.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
print("months:", len(strat_m))

out = report("r15-five-asset-mom-top2", strat_daily, strat_m, 12, spy_px, spy_m, trades,
             "2007-04->2026-10")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_fiveasset_top2.json", "w"), indent=2, ensure_ascii=False)
