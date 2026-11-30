"""r23-sahm-switch: Sahm-rule unemployment switch SPY/SHY. PRE_REGISTER §3d.
Monthly. Signal at month-end m uses SAHMREALTIME as of month m-1 (publication
lag guard: UNRATE is released the first Friday of the following month).
SAHM >= 0.50 -> hold SHY next month, else SPY. Execution: month-end signal,
first trading day of next month close (r23_common.build_monthly_switch).
Window: first holding month 2006-12 -> 2026-11 (240 months).
Cross-checks (report-only): SHY in 2008-02 area and 2020-04."""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns
from r23_common import load_adj, CAL, month_ends, build_monthly_switch

sahm = pd.read_csv("sahm.csv", index_col=0, parse_dates=True)["SAHMREALTIME"]
sahm.index = sahm.index.to_period("M")
print("SAHM range:", sahm.index.min(), "->", sahm.index.max(), "n=", len(sahm))
me = month_ends()
signals = []
for e in me:
    if e < pd.Timestamp("2006-11-30") or e > pd.Timestamp("2026-10-31"):
        continue
    # value as of month m-1
    prev_m = (e.to_period("M") - 1)
    v = float(sahm.loc[prev_m])
    hold = {"SHY": 1.0} if v >= 0.50 else {"SPY": 1.0}
    signals.append((e, hold, v))
print("signals:", len(signals), "first:", signals[0][0].date(),
      "last:", signals[-1][0].date())
print("SHY months:", sum(1 for _, h, _ in signals if "SHY" in h))
for e, h, v in signals:
    if "SHY" in h:
        print("  SHY holding month after", e.date(), "sahm(m-1)=", v)
strat_daily, legs, switches = build_monthly_switch([(e, h) for e, h, _ in signals])
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(),
      "->", strat_daily.index.max().date(), "legs:", legs, "switches:", switches)
# episodes: runs of SHY holding months
shy = [("SHY" in h) for _, h, _ in signals]
episodes = sum(1 for i, x in enumerate(shy) if x and (i == 0 or not shy[i-1]))
print("SHY episodes:", episodes)
spy = load_adj("SPY")
strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
out = report("r23-sahm-switch", strat_daily, strat_m, 12, spy, spy_m, legs,
             "2006-12->2026-11")
out["switches"] = switches
out["shy_months"] = int(sum(shy))
out["shy_episodes"] = int(episodes)
out["screen_dates"] = [str(strat_m.index[0].date()), str(strat_m.index[int(len(strat_m)*0.8)-1].date())]
out["holdout_dates"] = [str(strat_m.index[int(len(strat_m)*0.8)].date()), str(strat_m.index[-1].date())]
# cross-check: holding in Feb 2008 and Apr 2020 (holding month = signal month + 1)
hold_by_month = {}
for (e, h, v) in signals:
    hm = (e.to_period("M") + 1)
    hold_by_month[str(hm)] = list(h)[0]
print("cross-check 2008-02:", hold_by_month.get("2008-02"),
      "2020-04:", hold_by_month.get("2020-04"),
      "2024-09 (after 2024-08 false alarm):", hold_by_month.get("2024-09"))
out["cross_check"] = {"2008-02": hold_by_month.get("2008-02"),
                      "2020-04": hold_by_month.get("2020-04"),
                      "2024-09": hold_by_month.get("2024-09")}
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_r23-sahm-switch.json", "w"), indent=2, ensure_ascii=False)
