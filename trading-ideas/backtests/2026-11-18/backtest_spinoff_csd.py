"""r22-spinoff-csd: long CSD (Invesco S&P Spin-Off ETF) 100% vs SPY buy-and-hold.
Pre-registered in PRE_REGISTER.md §3d. Monthly, window 2007-01->2026-11
(19.9y, incl. 2008/2020/2022 bears). Month-end close execution, hold next
month. Cost 5bps one-way x turnover: turnover ~0 (always fully invested in
CSD), cost only once in the first month. legs = monthly holding entries
(239 months, same convention as §3a).
Event-layer spec (buy spinoff on listing day, hold 12m) NOT tested here:
event list cannot be built (>=100 events needed, Ceta has only 30 seeds);
recorded as backlog r22-spinoff (§3h).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns

csd = pd.read_csv("CSD_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
spy = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
print("CSD range:", csd.index.min().date(), "->", csd.index.max().date(), "n=", len(csd))
print("CSD inception check: first rows 2006-12:", csd.loc["2006-12"].head(3).to_dict())

strat_daily = csd.pct_change(fill_method=None).loc["2007-01-03":]
strat_daily.iloc[0] -= 0.0005  # one-time entry cost, first month only
strat_daily = strat_daily.dropna()
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(),
      "->", strat_daily.index.max().date())

strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
legs = len(strat_m)
print("months (legs):", legs)
out = report("r22-spinoff-csd", strat_daily, strat_m, 12, spy, spy_m, legs,
             "2007-01->2026-11")
out["entry_cost_note"] = "5bps deducted once on first holding day 2007-01-03; no further turnover (always 100% CSD)"
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_spinoff_csd.json", "w"), indent=2, ensure_ascii=False)
