"""r22-div-init: Michaely et al. (1995) dividend initiations.
Pre-registered in PRE_REGISTER.md §3k. Count settled first: 124 first-ever
Yahoo dividend dates >= 2006-01-01 among current S&P 500 constituents
(div_init_count.json) -> TESTABLE (>= 100).
Rule: buy at month-end of the ex-dividend month, hold 12 months (exit at the
month-end 12 months after entry), equal-weight across active positions,
monthly calendar-time portfolio. Execution follows edgar_common convention:
rebalance at month-end, execute next trading day close, cost = turnover x
5bps on execution day. 124 events; HONA (ex 2026-11-13) enters after the
price panel ends (2026-11-12) and is excluded -> 123 tradeable events.
Survivorship bias: current-constituent universe only (PRE_REGISTER §3k).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from edgar_common import PANEL, TDAYS, build_daily, run_report

inits = json.load(open("div_init_count.json"))["initiations"]
print("initiations:", len(inits))

# month-ends on the panel calendar
me = pd.Series(TDAYS).groupby(TDAYS.to_period("M")).max()
me = pd.DatetimeIndex(me.values)
print("month ends in panel:", me.min().date(), "->", me.max().date(), "n=", len(me))

# normalize ticker symbols to panel columns
norm = {c.replace(".", "-").upper(): c for c in PANEL.columns}
events = []
for t, d in inits.items():
    key = t.replace(".", "-").upper()
    if key not in norm:
        print("WARN not in panel:", t)
        continue
    events.append((norm[key], pd.Timestamp(d)))
print("events in panel:", len(events))

holdings_list = []
active_counts = []
for m in me:
    # entry month-end = last trading day of ex-date month; exit 12 months later
    act = []
    for t, d in events:
        entry = me[me >= d][0] if (me >= d).any() else None
        if entry is None:
            continue
        exit_m = entry + pd.DateOffset(months=12)
        # exit month-end: last trading day of the exit month
        exit_candidates = me[me >= exit_m.replace(day=1)]
        exit_me = exit_candidates[0] if len(exit_candidates) else None
        if entry <= m and (exit_me is None or m < exit_me):
            act.append(t)
    if act:
        holdings_list.append((m, sorted(act), []))
        active_counts.append((m.date(), len(act)))
print("rebalance months:", len(holdings_list))
print("active counts (first 5):", active_counts[:5], "max:", max(c for _, c in active_counts),
      "mean:", round(float(np.mean([c for _, c in active_counts])), 2))

strat_daily, legs = build_daily(holdings_list)
print("daily n:", len(strat_daily), strat_daily.index.min().date(),
      "->", strat_daily.index.max().date(), "legs:", legs)
out = run_report("r22-div-init", strat_daily, legs, "2006-03->2026-11")
out["n_events"] = len(events)
out["n_tradeable"] = len([1 for t, d in events if (me >= d).any()])
out["active_max"] = max(c for _, c in active_counts)
out["active_mean"] = round(float(np.mean([c for _, c in active_counts])), 2)
json.dump(out, open("results_div_init.json", "w"), indent=2, ensure_ascii=False)
