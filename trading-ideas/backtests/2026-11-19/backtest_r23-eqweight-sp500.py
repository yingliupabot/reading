"""r23-eqweight-sp500: 100% RSP buy-and-hold vs SPY. PRE_REGISTER §3b.
Daily window 2006-01-03->2026-11-18. Cost 5bps once on first holding day.
legs = monthly holding entries (240). Native freq monthly (r22-spinoff-csd
convention: report on monthly returns)."""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns
from r23_common import load_adj, CAL

rsp = load_adj("RSP")
spy = load_adj("SPY")
strat_daily = rsp.pct_change(fill_method=None).loc["2006-01-03":]
strat_daily.iloc[0] -= 0.0005
strat_daily = strat_daily.dropna()
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(),
      "->", strat_daily.index.max().date())
strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
legs = len(strat_m)
print("months (legs):", legs)
out = report("r23-eqweight-sp500", strat_daily, strat_m, 12, spy, spy_m, legs,
             "2006-01->2026-11")
out["screen_dates"] = [str(strat_m.index[0].date()), str(strat_m.index[int(len(strat_m)*0.8)-1].date())]
out["holdout_dates"] = [str(strat_m.index[int(len(strat_m)*0.8)].date()), str(strat_m.index[-1].date())]
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_r23-eqweight-sp500.json", "w"), indent=2, ensure_ascii=False)
