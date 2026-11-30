"""r22-inflation-compass-spy (RESCUE of r22-inflation-compass):
Diagnosis: single-sector holdings (XLK/XLE) in growth-up quadrants underperform
SPY breadth in bull markets; the compass's real component is the growth-down
defensive timing. Variant: growth-up -> SPY 100%; growth-down quadrants keep
the compass mapping (infl-up -> XLU; infl-down -> 50% XLP + 50% IEF).
Same signals, execution, cost and window as the parent (PRE_REGISTER §3a).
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

t5 = pd.read_csv("T5YIE.csv", index_col=0, parse_dates=True)["T5YIE"].sort_index()
t5_cal = t5.reindex(CAL).ffill()
pos_basket = (PX["XLE"] + PX["XLF"] + PX["XLI"] + PX["XLB"]) / 4
neg_basket = (PX["XLP"] + PX["XLV"] + PX["XLU"]) / 3
ratio = pos_basket / neg_basket

me = pd.Series(CAL).groupby(CAL.to_period("M")).max()
me = pd.DatetimeIndex(me.values)
sma200 = SPY.rolling(200).mean()

signals = []
for e in me:
    if e < pd.Timestamp("2006-11-30"):
        continue
    if e > pd.Timestamp("2026-10-31"):
        break
    i = CAL.get_loc(e)
    growth_up = bool(SPY.loc[e] > sma200.loc[e])
    t5_now = t5_cal.loc[e]
    t5_60 = t5_cal.iloc[i - 60]
    r = ratio.iloc[i - 59:i + 1]
    slope = float(np.polyfit(np.arange(len(r)), r.values, 1)[0])
    infl_up = bool(t5_now > 2.0 and (t5_now > t5_60 or slope > 0))
    if growth_up:
        hold = ("SPY",)
    elif infl_up:
        hold = ("XLU",)
    else:
        hold = ("XLP", "IEF")
    signals.append((e, hold))
print("signals:", len(signals))

strat_daily = pd.Series(index=CAL, dtype=float)
cost_day = {}
prev_hold = None
legs = 0
switches = 0
for k, (sig_date, hold) in enumerate(signals):
    nxt_month = (sig_date + pd.offsets.MonthBegin(1))
    exec_day = CAL[CAL >= nxt_month][0]
    legs += 1
    if prev_hold is not None and tuple(hold) != tuple(prev_hold):
        switches += 1
    w_new = {t: 1.0 / len(hold) for t in hold}
    w_old = ({t: 1.0 / len(prev_hold) for t in prev_hold} if prev_hold else {})
    keys = set(w_new) | set(w_old)
    turnover = sum(abs(w_new.get(k2, 0.0) - w_old.get(k2, 0.0)) for k2 in keys)
    if turnover > 0:
        cost_day[exec_day] = turnover * 0.0005
    if k + 1 < len(signals):
        nxt_month2 = (signals[k + 1][0] + pd.offsets.MonthBegin(1))
        nxt_exec = CAL[CAL >= nxt_month2][0]
    else:
        nxt_exec = CAL[-1] + pd.Timedelta(days=1)
    days = CAL[(CAL > exec_day) & (CAL <= nxt_exec)]
    if len(hold) == 1:
        strat_daily.loc[days] = RET[hold[0]].loc[days] if hold[0] != "SPY" else SPY.pct_change(fill_method=None).loc[days]
    else:
        strat_daily.loc[days] = (RET[hold[0]].loc[days] + RET[hold[1]].loc[days]) / 2
    prev_hold = hold
strat_daily = strat_daily.dropna()
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c
print("strat daily n:", len(strat_daily), "legs:", legs, "switches:", switches)

spy = SPY
strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
out = report("r22-inflation-compass-spy", strat_daily, strat_m, 12, spy, spy_m, legs,
             "2006-12->2026-11")
out["switches"] = switches
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_inflation_compass_spy.json", "w"), indent=2, ensure_ascii=False)
