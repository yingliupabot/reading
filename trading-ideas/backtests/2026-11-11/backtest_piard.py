"""r15-piard-seasonality: Piard Annual Seasonality (Fred Piard country calendars).
Pre-registered in PRE_REGISTER.md. Calendar only:
- Nov-Apr: EWS + EWZ; Oct-Dec & Mar-Apr: EWG; else BIL.
- In-season countries equal weight (Nov-Dec: 3 x 33.3%; Jan-Feb: 2 x 50%;
  Mar-Apr: 3 x 33.3%; Oct: EWG 100%); out-of-season months 100% BIL.
- Rebalance first trading day of each month (close execution).
- Cost: turnover x 5bps one-way. Trades = legs (slot changes).
Window 2007-06->2026-10 (BIL inception 2007-05-25; see PRE_REGISTER amendment).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

px = {t: load(t) for t in ["EWS", "EWZ", "EWG", "BIL"]}
spy_px = load("SPY")

def weights_for_month(year, month):
    w = {}
    if month in (11, 12, 1, 2, 3, 4):
        w["EWS"] = 1.0
        w["EWZ"] = 1.0
    if month in (10, 11, 12, 3, 4):
        w["EWG"] = 1.0
    if not w:
        return {"BIL": 1.0}
    n = len(w)
    return {k: 1.0 / n for k in w}

# holding months 2007-06 .. 2026-10
months = pd.period_range("2007-06", "2026-10", freq="M")
dret = {t: s.pct_change() for t, s in px.items()}
strat_daily = pd.Series(index=spy_px.index, dtype=float)
cost_day = {}
prev_w = {}
trades = 0
for per in months:
    w = weights_for_month(per.year, per.month)
    keys = set(prev_w) | set(w)
    trades += sum(1 for k in keys if abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) > 1e-9)
    buys = sum(max(w.get(k, 0.0) - prev_w.get(k, 0.0), 0.0) for k in keys)
    sells = sum(max(prev_w.get(k, 0.0) - w.get(k, 0.0), 0.0) for k in keys)
    cost = (buys + sells) * 0.0005
    days = spy_px.loc[per.start_time:per.end_time].index
    days = [d for d in days if d in spy_px.index]
    if len(days) == 0:
        prev_w = w
        continue
    cost_day[days[0]] = cost
    for d in days:
        strat_daily.loc[d] = sum(wi * dret[f].loc[d] for f, wi in w.items())
    prev_w = w
print("trades (legs):", trades)
strat_daily = strat_daily.loc["2007-06-01":"2026-10-31"].dropna()
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())

strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy_px.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
print("months:", len(strat_m))

out = report("r15-piard-seasonality", strat_daily, strat_m, 12, spy_px, spy_m, trades,
             "2007-06->2026-10")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_piard.json", "w"), indent=2, ensure_ascii=False)
