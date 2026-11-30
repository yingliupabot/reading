"""03 spy-tlt-relmom: monthly, past-12m return winner of SPY/TLT, always invested."""
import pandas as pd, numpy as np, json, os, sys
sys.path.insert(0, os.path.expanduser("~/workspace/goals/idea-catalog/hidden_files/2026-11-01-daily-digging-1100/new-ideas/common"))
from lib import load, segment_report, monthly_weights_sim, BASE

d, me = load()
assets = ["SPY", "TLT"]
mret = me[assets].pct_change().dropna()
mret.index = mret.index.to_period("M")
hold = pd.period_range("2003-08", "2026-10", freq="M")
targets = {}
for m in hold:
    form = mret.loc[m - 12:m - 1, assets]
    assert len(form) == 12, (m, len(form))
    f = (1 + form).prod() - 1
    winner = f.sort_values(ascending=False).index[0]
    w = pd.Series(0.0, index=assets); w[winner] = 1.0
    targets[m] = w
target_w = pd.DataFrame(targets).T
net, legs, nreb = monthly_weights_sim(target_w, mret.loc[hold, assets])
switches = int((target_w["SPY"].diff().fillna(0) != 0).sum())  # entry-leg trades
spy = mret.loc[hold, "SPY"]
spy_d = d["SPY"].dropna()
dd = spy_d / spy_d.cummax() - 1.0
bear_day = (dd <= -0.20)
bear_month = bear_day.groupby(bear_day.index.to_period("M")).any().reindex(hold).fillna(False)
rep = segment_report("spy-tlt-relmom", net, spy, 12, bear_month, 223)
out = {"strategy": "spy-tlt-relmom", "window": "2003-08 -> 2026-10",
       "selection": "2003-08 -> 2022-02", "holdout": "2022-03 -> 2026-10",
       "n_holding_months": len(hold), "trades_switches": switches,
       "trades_legs": legs, "rebalances": nreb,
       "bear_months_in_window": int(bear_month.sum()), "segments": rep}
print(json.dumps(out, indent=1, ensure_ascii=False))
os.makedirs(BASE + "/03-spy-tlt-relmom", exist_ok=True)
json.dump(out, open(BASE + "/03-spy-tlt-relmom/results.json", "w"), indent=1, ensure_ascii=False)
target_w.to_csv(BASE + "/03-spy-tlt-relmom/target_weights.csv")
net.to_csv(BASE + "/03-spy-tlt-relmom/net_monthly_returns.csv")
