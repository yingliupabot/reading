"""r23-jan-barometer-ffd: RESCUE of r23-jan-barometer (RUN_LOG pre-registration).
Diagnosis: the full-January signal is coarse (12/21 up-Jans) and slow -- e.g.
Jan 2020 was up, so the strategy rode SPY through the COVID crash and the
bear segment fails (-0.802 vs -0.438). Fix: First Five Days variant -- if the
SPY return over the first 5 trading days of January is > 0, hold SPY Feb-Dec,
else SHY (same Feb-Dec holding window, January in SHY, same execution and
costs as r23-jan-barometer). Jan 2006 FFD return is vs the 2006-01-03 close.
Window 2006-2026 (21 decisions). legs = SPY holding months."""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns
from r23_common import load_adj, CAL, month_ends

spy = load_adj("SPY")
shy = load_adj("SHY")
ret_spy = spy.pct_change(fill_method=None)
ret_shy = shy.pct_change(fill_method=None)
me = month_ends()
ffd_ret = {}
for y in range(2006, 2027):
    jan_days = CAL[(CAL >= pd.Timestamp(f"{y}-01-01")) & (CAL < pd.Timestamp(f"{y}-02-01"))]
    dec_me_prev = [d for d in me if d.year == y - 1 and d.month == 12]
    base = spy.loc[dec_me_prev[0]] if dec_me_prev else spy.loc["2006-01-03"]
    ffd_ret[y] = float(spy.loc[jan_days[4]] / base - 1)
print("FFD returns:", {y: round(v, 4) for y, v in ffd_ret.items()})
print("up-FFD:", sum(1 for v in ffd_ret.values() if v > 0), "/ 21")

strat_daily = pd.Series(index=CAL, dtype=float)
cost_day = {}
legs = 0
switches = 0
decisions = []
prev_hold = None
for y in range(2006, 2027):
    up = ffd_ret[y] > 0
    decisions.append((y, round(ffd_ret[y], 4), "SPY" if up else "SHY"))
    jan_me = [d for d in me if d.year == y and d.month == 1][0]
    jan_days = CAL[(CAL >= pd.Timestamp(f"{y}-01-01")) & (CAL <= jan_me)]
    jan_days = jan_days[jan_days >= pd.Timestamp("2006-01-03")]
    if len(jan_days):
        strat_daily.loc[jan_days] = ret_shy.loc[jan_days]
    if prev_hold is not None and prev_hold != "SHY":
        switches += 1
        cost_day[jan_days[0]] = cost_day.get(jan_days[0], 0.0) + 0.0005
    prev_hold = "SHY"
    feb_first = CAL[CAL >= pd.Timestamp(f"{y}-02-01")][0]
    dec_me = [d for d in me if d.year == y and d.month == 12]
    end_d = dec_me[0] if dec_me else CAL[-1]
    hold_days = CAL[(CAL >= feb_first) & (CAL <= end_d)]
    hold = "SPY" if up else "SHY"
    r = ret_spy.loc[hold_days] if hold == "SPY" else ret_shy.loc[hold_days]
    strat_daily.loc[hold_days] = r
    if hold == "SPY":
        legs += len(pd.period_range(hold_days[0].to_period("M"), hold_days[-1].to_period("M"), freq="M"))
    if hold != prev_hold:
        switches += 1
        cost_day[feb_first] = cost_day.get(feb_first, 0.0) + 0.0005
    prev_hold = hold
strat_daily = strat_daily.dropna()
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c
print("strat daily n:", len(strat_daily), "legs (SPY months):", legs,
      "switches:", switches)
print("decisions:", decisions)
strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
out = report("r23-jan-barometer-ffd", strat_daily, strat_m, 12, spy, spy_m, legs,
             "2006-01->2026-11")
out["switches"] = switches
out["decisions"] = [{"year": y, "ffd_ret": jr, "hold": h} for y, jr, h in decisions]
out["up_ffd"] = int(sum(1 for v in ffd_ret.values() if v > 0))
out["screen_dates"] = [str(strat_m.index[0].date()), str(strat_m.index[int(len(strat_m)*0.8)-1].date())]
out["holdout_dates"] = [str(strat_m.index[int(len(strat_m)*0.8)].date()), str(strat_m.index[-1].date())]
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_r23-jan-barometer-ffd.json", "w"), indent=2, ensure_ascii=False)
