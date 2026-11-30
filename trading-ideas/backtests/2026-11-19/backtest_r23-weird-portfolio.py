"""r23-weird-portfolio: Value Stock Geek Weird Portfolio, equal-weight 6 funds
VBR/VSS/VNQ/VNQI/TLT/GLD, annual rebalance at Dec month-end close.
PRE_REGISTER §3k. Monthly window 2010-11->2026-11 (193 months, VNQI listed
2010-11-01, no proxy used). legs = months x 6 = 1158.
Cost = turnover x 5bps at each annual rebalance (r23_common)."""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns
from r23_common import load_adj, CAL, build_static_portfolio

tickers = ["VBR", "VSS", "VNQ", "VNQI", "TLT", "GLD"]
strat_daily, legs, n_reb = build_static_portfolio(
    tickers, [1.0 / 6] * 6, "2010-11-01", "2026-11-18")
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(),
      "->", strat_daily.index.max().date(), "legs:", legs, "rebalances:", n_reb)
spy = load_adj("SPY")
strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
print("months:", len(strat_m))
out = report("r23-weird-portfolio", strat_daily, strat_m, 12, spy, spy_m, legs,
             "2010-11->2026-11")
out["rebalances"] = n_reb
out["screen_dates"] = [str(strat_m.index[0].date()), str(strat_m.index[int(len(strat_m)*0.8)-1].date())]
out["holdout_dates"] = [str(strat_m.index[int(len(strat_m)*0.8)].date()), str(strat_m.index[-1].date())]
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_r23-weird-portfolio.json", "w"), indent=2, ensure_ascii=False)
