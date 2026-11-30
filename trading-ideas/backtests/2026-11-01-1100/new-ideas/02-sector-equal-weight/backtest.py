"""02 sector-equal-weight: monthly, 9 sector SPDRs, 1/9 each, rebalance monthly."""
import pandas as pd, numpy as np, json, os, sys
sys.path.insert(0, os.path.expanduser("~/workspace/goals/idea-catalog/hidden_files/2026-11-01-daily-digging-1100/new-ideas/common"))
from lib import load, segment_report, monthly_weights_sim, BASE

d, me = load()
sectors = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
mret = me[sectors + ["SPY"]].pct_change().dropna()
mret.index = mret.index.to_period("M")
hold = pd.period_range("1999-07", "2026-10", freq="M")
target_w = pd.DataFrame(1 / 9, index=hold, columns=sectors)
net, legs, nreb = monthly_weights_sim(target_w, mret.loc[hold, sectors])
spy = mret.loc[hold, "SPY"]
spy_d = d["SPY"].dropna()
dd = spy_d / spy_d.cummax() - 1.0
bear_day = (dd <= -0.20)
bear_month = bear_day.groupby(bear_day.index.to_period("M")).any().reindex(hold).fillna(False)
rep = segment_report("sector-equal-weight", net, spy, 12, bear_month, 262)
out = {"strategy": "sector-equal-weight", "window": "1999-07 -> 2026-10",
       "selection": "1999-07 -> 2021-04", "holdout": "2021-05 -> 2026-10",
       "n_holding_months": len(hold), "trades_legs": legs, "rebalances": nreb,
       "bear_months_in_window": int(bear_month.sum()), "segments": rep}
print(json.dumps(out, indent=1, ensure_ascii=False))
os.makedirs(BASE + "/02-sector-equal-weight", exist_ok=True)
json.dump(out, open(BASE + "/02-sector-equal-weight/results.json", "w"), indent=1, ensure_ascii=False)
net.to_csv(BASE + "/02-sector-equal-weight/net_monthly_returns.csv")
