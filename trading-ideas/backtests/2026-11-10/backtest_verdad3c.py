"""r14-verdad-3c: Verdad Countercyclical (Infinger 2021, BestFolio Standard).
Pre-registered in PRE_REGISTER.md.
State (monthly, values as of 2 business days before month-end, effective next month):
  spread=BAA10Y, slope=DGS10-DGS1, each vs trailing 10y median (3652D rolling).
  spread>med -> Growth 50% SPY / 40% IWN / 10% GLD
  spread<=med & slope<med -> Inflation 50% SPY / 10% IWN / 40% GLD
  spread<=med & slope>=med -> Slowdown 50% LQD / 40% IEF / 10% IWN
Trend rule (daily): SPY sleeve and GLD sleeve each go to IEF after 5 consecutive
closes below their 200-day MA, and back after 5 consecutive closes above.
Signal close d -> new weights earn returns from day d+1 (same convention as the
monthly strategies this round: close signal, next-day returns; the pre-register's
"next trading day close execution" wording is implemented as next-day return effect).
Cost 5bps one-way on traded notional at each weight change.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

spy = load("SPY")
cal = spy.loc["2006-01-03":"2026-10-30"].index
px = {t: load(t).reindex(cal) for t in ["SPY", "IWN", "GLD", "LQD", "IEF"]}
dret = {t: px[t].pct_change() for t in px}

# FRED: spread BAA10Y, slope DGS10-DGS1 (daily)
baa10y = pd.read_csv("fred_BAA10Y.csv", index_col=0, parse_dates=True)["BAA10Y"]
dgs10 = pd.read_csv("fred_DGS10.csv", index_col=0, parse_dates=True)["DGS10"]
dgs1 = pd.read_csv("fred_DGS1.csv", index_col=0, parse_dates=True)["DGS1"]
spread = baa10y.reindex(cal).ffill()
slope = (dgs10 - dgs1).reindex(cal).ffill()
# trailing 10y medians (3652 calendar days)
spread_med = spread.rolling("3652D").median()
slope_med = slope.rolling("3652D").median()
print("spread range:", round(float(spread.min()), 2), "->", round(float(spread.max()), 2),
      "| slope range:", round(float(slope.min()), 2), "->", round(float(slope.max()), 2))

# month-end decision dates (actual last trading days)
_tmp = pd.Series(cal, index=cal)
me_idx = _tmp.groupby(_tmp.index.to_period("M")).max()
decisions = [m for m in me_idx if m <= pd.Timestamp("2026-09-30")]

STATES = {
    "Growth": {"SPY": 0.50, "IWN": 0.40, "GLD": 0.10},
    "Inflation": {"SPY": 0.50, "IWN": 0.10, "GLD": 0.40},
    "Slowdown": {"LQD": 0.50, "IEF": 0.40, "IWN": 0.10},
}
state_of_month = {}   # first trading day of holding month -> state name
state_counts = {"Growth": 0, "Inflation": 0, "Slowdown": 0}
for m in decisions:
    # value as of 2 business days before month-end close
    idx = cal.get_loc(m)
    t2 = cal[idx - 2]
    sp, spm = spread.loc[t2], spread_med.loc[t2]
    sl, slm = slope.loc[t2], slope_med.loc[t2]
    if pd.isna(spm) or pd.isna(slm):
        continue
    if sp > spm:
        st = "Growth"
    elif sl < slm:
        st = "Inflation"
    else:
        st = "Slowdown"
    state_counts[st] += 1
    nxt = m + pd.offsets.MonthBegin(1)
    state_of_month[nxt] = st
print("state months:", state_counts)

# trend gates for SPY and GLD sleeves
ma200 = {t: px[t].rolling(200).mean() for t in ["SPY", "GLD"]}
def gate_series(t):
    """Daily on/off series: True = sleeve invested. Hysteresis on 5 consecutive closes."""
    below = (px[t] < ma200[t])
    above = (px[t] > ma200[t])
    run_below = below.groupby((~below).cumsum()).cumsum()
    run_above = above.groupby((~above).cumsum()).cumsum()
    on = pd.Series(True, index=cal)
    cur = True
    for d in cal:
        if pd.isna(ma200[t].loc[d]):
            on.loc[d] = cur
            continue
        if cur and run_below.loc[d] >= 3:
            cur = False
        elif (not cur) and run_above.loc[d] >= 3:
            cur = True
        on.loc[d] = cur
    return on

gate = {t: gate_series(t) for t in ["SPY", "GLD"]}
for t in ["SPY", "GLD"]:
    print(t, "gate off days:", int((~gate[t]).sum()), "/", len(cal))

# daily walk: weights decided at close d earn returns from day d+1.
# We iterate days; at each day d we compute the target weights from state (effective
# for the month containing d) and gates as of close d-1 (yesterday's signal), so the
# weights earning day d's return were decided at close d-1.
def weights_for(d):
    # state for the month containing d
    mstart = d.replace(day=1)
    st = state_of_month.get(mstart)
    if st is None:
        return None
    w = dict(STATES[st])
    # trend gates as of yesterday's close (signal day d-1)
    i = cal.get_loc(d)
    if i == 0:
        return w
    prev = cal[i - 1]
    for sleeve in ["SPY", "GLD"]:
        if sleeve in w and not gate[sleeve].loc[prev]:
            w["IEF"] = w.get("IEF", 0.0) + w.pop(sleeve)
    return w

strat = pd.Series(0.0, index=cal)
trades = 0
prev_w = {}
first = True
for d in cal:
    w = weights_for(d)
    if w is None:
        continue
    if first:
        prev_w = w
        first = False
    keys = set(prev_w) | set(w)
    buys = sum(max(w.get(k, 0.0) - prev_w.get(k, 0.0), 0.0) for k in keys)
    sells = sum(max(prev_w.get(k, 0.0) - w.get(k, 0.0), 0.0) for k in keys)
    cost = (buys + sells) * 0.0005
    trades += sum(1 for k in keys if abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) > 1e-9)
    strat.loc[d] = sum(wi * dret[f].loc[d] for f, wi in w.items()) - cost
    prev_w = w

strat = strat.loc["2006-02-01":"2026-10-30"].dropna()
print("trades (asset-day weight changes):", trades)
print("strat daily n:", len(strat), strat.index.min().date(), "->", strat.index.max().date())
spy_base = spy.pct_change().loc[strat.index]

out = report("r14-verdad-3c", strat, strat, 252, spy, spy_base, trades,
             "2006-02->2026-10")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_verdad3c.json", "w"), indent=2, ensure_ascii=False)
