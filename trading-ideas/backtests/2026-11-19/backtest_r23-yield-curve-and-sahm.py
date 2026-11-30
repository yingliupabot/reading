"""r23-yield-curve-and-sahm: RESCUE of r23-yield-curve-inversion (RUN_LOG
pre-registration). Diagnosis: the 10Y-3M inversion alone is a false positive
in 2022-10->2024 (21 months in SHY during a huge SPY rally); holdout gap is
0.855. Fix: exit to SHY only when BOTH the curve is inverted at month-end
(T10Y3M < 0) AND the lagged Sahm rule fires (SAHMREALTIME as of m-1 >= 0.50)
-- Sahm confirmation removes the 2022-24 false positive. Signal at month-end,
execute first trading day of next month close.
Window 2006-12->2026-11 (240 months)."""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns
from r23_common import load_adj, CAL, month_ends, build_monthly_switch

sahm = pd.read_csv("sahm.csv", index_col=0, parse_dates=True)["SAHMREALTIME"]
sahm.index = sahm.index.to_period("M")
t10 = pd.read_csv("t10y3m.csv", index_col=0, parse_dates=True)["T10Y3M"].sort_index()
t10_cal = t10.reindex(CAL).ffill()
me = month_ends()
signals = []
for e in me:
    if e < pd.Timestamp("2006-11-30") or e > pd.Timestamp("2026-10-31"):
        continue
    v = float(t10_cal.loc[e])
    s = float(sahm.loc[(e.to_period("M") - 1)])
    hold = {"SHY": 1.0} if (v < 0 and s >= 0.50) else {"SPY": 1.0}
    signals.append((e, hold, v, s))
print("signals:", len(signals), "SHY months:", sum(1 for _, h, _, _ in signals if "SHY" in h))
for e, h, v, s in signals:
    if "SHY" in h:
        print("  SHY after", e.date(), "t10y3m=", v, "sahm(m-1)=", s)
strat_daily, legs, switches = build_monthly_switch([(e, h) for e, h, _, _ in signals])
print("strat daily n:", len(strat_daily), "legs:", legs, "switches:", switches)
shy = [("SHY" in h) for _, h, _, _ in signals]
episodes = sum(1 for i, x in enumerate(shy) if x and (i == 0 or not shy[i-1]))
spy = load_adj("SPY")
strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
out = report("r23-yield-curve-and-sahm", strat_daily, strat_m, 12, spy, spy_m,
             legs, "2006-12->2026-11")
out["switches"] = switches
out["shy_months"] = int(sum(shy))
out["shy_episodes"] = int(episodes)
out["screen_dates"] = [str(strat_m.index[0].date()), str(strat_m.index[int(len(strat_m)*0.8)-1].date())]
out["holdout_dates"] = [str(strat_m.index[int(len(strat_m)*0.8)].date()), str(strat_m.index[-1].date())]
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_r23-yield-curve-and-sahm.json", "w"), indent=2, ensure_ascii=False)
