"""r17-haa: Hybrid Asset Allocation (Keller & Keuning 2023, SSRN).
Pre-registered in PRE_REGISTER.md. Canary = TIP 13612 momentum
(mean of 1/3/6/12m total returns); >0 risk-on else defensive.
Risk-on: top 4 of 9 (SPY, QQQ, IWM, VEA, VWO, VNQ, DBC, IEF, TLT) by same
score, 25% each. Defensive: IEF vs BIL by 13612 score, 100%.
PDBC replaced by DBC (same DBIQ index, predecessor fund).
Month-end signal, next trading day close execution. Textbook execution:
holdings earn from the trading day after the execution day; cost on the
execution day (old holding's return that day). Cost (buys+sells) x 5bps.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns

def next_td(idx, d):
    i = idx.searchsorted(d, side="right")
    return idx[min(i, len(idx) - 1)]

OFF = ["SPY", "QQQ", "IWM", "VEA", "VWO", "VNQ", "DBC", "IEF", "TLT"]

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

px = {t: load(t) for t in OFF + ["TIP", "BIL"]}
spy_px = px["SPY"]
me = {t: s.resample("M").last() for t, s in px.items()}

def score(t, m):
    return float(np.mean([me[t].loc[m] / me[t].shift(n).loc[m] - 1 for n in [1, 3, 6, 12]]))

months = me["SPY"].index
# VEA month-end series starts 2007-07; 12m score needs 12 prior month-ends -> first 2008-07
decisions = [m for m in months if m >= pd.Timestamp("2008-07-31") and m <= pd.Timestamp("2026-10-31")]
print("decisions:", len(decisions), decisions[0].date(), "->", decisions[-1].date())
for t in OFF + ["TIP", "BIL"]:
    print(" ", t, "me start:", me[t].index.min().date(), "score@2008-07:", round(score(t, decisions[0]), 4))

dret = {t: s.pct_change().reindex(spy_px.index).fillna(0.0) for t, s in px.items()}

holdings = {}
prev_w = {}
trades = 0
canary_on = 0
for m in decisions:
    if score("TIP", m) > 0:
        canary_on += 1
        top4 = sorted(OFF, key=lambda f: score(f, m), reverse=True)[:4]
        w = {f: 0.25 for f in top4}
    else:
        w = {"IEF": 1.0} if score("IEF", m) > score("BIL", m) else {"BIL": 1.0}
    keys = set(prev_w) | set(w)
    trades += sum(1 for k in keys if abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) > 1e-9)
    holdings[m] = w
    prev_w = w
print("trades (weight-change legs):", trades, "| risk-on months:", canary_on, "/", len(decisions))

strat_daily = pd.Series(index=spy_px.index, dtype=float)
cost_day = {}
prev_w = {}
dec_sorted = sorted(holdings)
for i, m in enumerate(dec_sorted):
    w = holdings[m]
    keys = set(prev_w) | set(w)
    buys = sum(max(w.get(k, 0.0) - prev_w.get(k, 0.0), 0.0) for k in keys)
    sells = sum(max(prev_w.get(k, 0.0) - w.get(k, 0.0), 0.0) for k in keys)
    exec_day = next_td(spy_px.index, m)
    cost_day[exec_day] = (buys + sells) * 0.0005
    nxt_m = dec_sorted[i + 1] if i + 1 < len(dec_sorted) else pd.Timestamp("2026-11-30")
    nxt_exec = next_td(spy_px.index, nxt_m)
    days = spy_px.index[(spy_px.index > exec_day) & (spy_px.index <= nxt_exec)]
    for d in days:
        strat_daily.loc[d] = sum(wi * dret[f].loc[d] for f, wi in w.items())
    prev_w = w
strat_daily = strat_daily.dropna()
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c

strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy_px.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
print("months:", len(strat_m))

out = report("r17-haa", strat_daily, strat_m, 12, spy_px, spy_m, trades,
             "2008-07->2026-11")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_haa.json", "w"), indent=2, ensure_ascii=False)
