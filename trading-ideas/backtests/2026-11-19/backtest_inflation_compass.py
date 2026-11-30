"""r22-inflation-compass: Varadi Inflation Compass (Original), monthly.
Pre-registered in PRE_REGISTER.md §3a. Signal at month-end close, execute at
first trading day of next month close, hold that month, 100% single holding
(or 50/50 XLP+IEF). Cost 5bps one-way on gross turnover, deducted on exec day.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns

CAL = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True).index

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

SPY = load("SPY")
PX = {t: load(t).reindex(CAL) for t in
      ["XLE", "XLK", "XLU", "XLP", "IEF", "XLF", "XLI", "XLB", "XLV"]}
RET = {t: PX[t].pct_change(fill_method=None) for t in PX}

# --- T5YIE on SPY trading calendar (ffill) ---
t5 = pd.read_csv("T5YIE.csv", index_col=0, parse_dates=True)["T5YIE"].sort_index()
t5_cal = t5.reindex(CAL).ffill()
print("T5YIE on CAL:", t5_cal.index.min().date(), "->", t5_cal.index.max().date(),
      "n=", len(t5_cal), "na:", int(t5_cal.isna().sum()))

# --- sector-implied inflation ratio + 60d OLS slope ---
pos_basket = (PX["XLE"] + PX["XLF"] + PX["XLI"] + PX["XLB"]) / 4
neg_basket = (PX["XLP"] + PX["XLV"] + PX["XLU"]) / 3
ratio = pos_basket / neg_basket
print("ratio na:", int(ratio.isna().sum()), "range:", ratio.index.min().date(), "->", ratio.index.max().date())

# month ends on SPY calendar
month_ends = CAL[CAL.to_period("M").to_timestamp("M") == CAL.normalize()]
# use groupby to get last trading day of each month robustly
me = pd.Series(CAL).groupby(CAL.to_period("M")).max()
me = pd.DatetimeIndex(me.values)
print("month ends:", me.min().date(), "->", me.max().date(), "n=", len(me))

sma200 = SPY.rolling(200).mean()

signals = []  # (signal_date, holding tuple)
for e in me:
    if e < pd.Timestamp("2006-11-30"):
        continue  # first signal 2006-11 month-end per PRE_REGISTER
    if e > pd.Timestamp("2026-10-31"):
        break  # last signal 2026-10 month-end -> holding month 2026-11
    i = CAL.get_loc(e)
    growth_up = bool(SPY.loc[e] > sma200.loc[e])
    t5_now = t5_cal.loc[e]
    t5_60 = t5_cal.iloc[i - 60]
    r = ratio.iloc[i - 59:i + 1]  # last 60 trading days incl. month-end
    x = np.arange(len(r))
    slope = float(np.polyfit(x, r.values, 1)[0]) if r.notna().all() else np.nan
    infl_up = bool(t5_now > 2.0 and (t5_now > t5_60 or slope > 0))
    if growth_up and infl_up:
        hold = ("XLE",)
    elif growth_up and not infl_up:
        hold = ("XLK",)
    elif not growth_up and infl_up:
        hold = ("XLU",)
    else:
        hold = ("XLP", "IEF")
    signals.append((e, hold, growth_up, infl_up, float(t5_now), float(t5_60), slope))
print("signals:", len(signals), "first:", signals[0][0].date(), "last:", signals[-1][0].date())
from collections import Counter
print("quadrant counts:", Counter((g, i) for _, _, g, i, _, _, _ in signals))
print("holding counts:", Counter(tuple(s[1]) for s in signals))

# --- build daily strategy returns: exec at first trading day of next month close ---
strat_daily = pd.Series(index=CAL, dtype=float)
cost_day = {}
prev_hold = None
legs = 0
switches = 0
exec_days = []
for k, (sig_date, hold, g, i, t5n, t560, sl) in enumerate(signals):
    # first trading day of the month after sig_date
    nxt_month = (sig_date + pd.offsets.MonthBegin(1))
    exec_day = CAL[CAL >= nxt_month][0]
    exec_days.append(exec_day)
    legs += 1  # monthly holding entry
    if prev_hold is not None and tuple(hold) != tuple(prev_hold):
        switches += 1
    # turnover = sum |w_new - w_old| (weights on the 5 possible legs)
    w_new = {t: 1.0 / len(hold) for t in hold}
    w_old = ({t: 1.0 / len(prev_hold) for t in prev_hold} if prev_hold else {})
    keys = set(w_new) | set(w_old)
    turnover = sum(abs(w_new.get(k2, 0.0) - w_old.get(k2, 0.0)) for k2 in keys)
    if turnover > 0:
        cost_day[exec_day] = turnover * 0.0005
    # days earning this holding: (exec_day, next exec_day]
    if k + 1 < len(signals):
        nxt_month2 = (signals[k + 1][0] + pd.offsets.MonthBegin(1))
        nxt_exec = CAL[CAL >= nxt_month2][0]
    else:
        nxt_exec = CAL[-1] + pd.Timedelta(days=1)
    days = CAL[(CAL > exec_day) & (CAL <= nxt_exec)]
    if len(hold) == 1:
        strat_daily.loc[days] = RET[hold[0]].loc[days]
    else:
        strat_daily.loc[days] = (RET[hold[0]].loc[days] + RET[hold[1]].loc[days]) / 2
    prev_hold = hold
strat_daily = strat_daily.dropna()
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(),
      "->", strat_daily.index.max().date())
print("legs (monthly entries):", legs, "switches:", switches)

spy = SPY
strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
print("months:", len(strat_m))
out = report("r22-inflation-compass", strat_daily, strat_m, 12, spy, spy_m, legs,
             "2006-12->2026-11")
out["switches"] = switches
out["quadrant_counts"] = {f"{g},{i}": int(v) for (g, i), v in
                          Counter((g, i) for _, _, g, i, _, _, _ in signals).items()}
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_inflation_compass.json", "w"), indent=2, ensure_ascii=False)
