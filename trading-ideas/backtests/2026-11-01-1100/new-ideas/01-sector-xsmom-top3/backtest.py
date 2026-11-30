"""01 sector-xsmom-top3: monthly, 9 sector SPDRs, past-6m return, top3 equal weight."""
import pandas as pd, numpy as np, json, os, sys
sys.path.insert(0, os.path.expanduser("~/workspace/goals/idea-catalog/hidden_files/2026-11-01-daily-digging-1100/new-ideas/common"))
from lib import load, sharpe, cumret, maxdd, segment_report, monthly_weights_sim, BASE

d, me = load()
sectors = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
mret = me[sectors + ["SPY"]].pct_change().dropna()
mret.index = mret.index.to_period("M")
# holding months 1999-07..2026-10; formation = months m-6..m-1
hold = pd.period_range("1999-07", "2026-10", freq="M")
targets = {}
for m in hold:
    form = mret.loc[m - 6:m - 1, sectors]
    assert len(form) == 6, (m, len(form))
    f = (1 + form).prod() - 1
    top3 = f.sort_values(ascending=False).index[:3]
    w = pd.Series(0.0, index=sectors)
    w[top3] = 1 / 3
    targets[m] = w
target_w = pd.DataFrame(targets).T
net, legs, nreb = monthly_weights_sim(target_w, mret.loc[hold, sectors])
spy = mret.loc[hold, "SPY"]
# bear months: any day in month with SPY dd <= -20%
spy_d = d["SPY"].dropna()
dd = spy_d / spy_d.cummax() - 1.0
bear_day = (dd <= -0.20)
bear_month = bear_day.groupby(bear_day.index.to_period("M")).any().reindex(hold).fillna(False)
rep = segment_report("sector-xsmom-top3", net, spy, 12, bear_month, 262)
out = {"strategy": "sector-xsmom-top3", "window": "1999-07 -> 2026-10",
       "selection": "1999-07 -> 2021-04", "holdout": "2021-05 -> 2026-10",
       "n_holding_months": len(hold), "trades_legs": legs, "rebalances": nreb,
       "bear_months_in_window": int(bear_month.sum()), "segments": rep}
print(json.dumps(out, indent=1, ensure_ascii=False))
os.makedirs(BASE + "/01-sector-xsmom-top3", exist_ok=True)
json.dump(out, open(BASE + "/01-sector-xsmom-top3/results.json", "w"), indent=1, ensure_ascii=False)
target_w.to_csv(BASE + "/01-sector-xsmom-top3/target_weights.csv")
net.to_csv(BASE + "/01-sector-xsmom-top3/net_monthly_returns.csv")
