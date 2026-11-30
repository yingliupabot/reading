"""r17-credit-rates: Tactfolio Credit & Rates v3 (2026-11-11).
Pre-registered in PRE_REGISTER.md. Daily. At each close:
 gate 1: DGS2 change over past 63 trading days <= 0.4pp;
 gate 2: Baa spread (BAA - DGS10) below its past-126-trading-day mean.
Both pass -> TQQQ. Else if no crash day in past 21 trading days
(QQQ daily ret < trailing-63d mean - 2*std) -> QLD. Else BIL.
Point-in-time notes: BAA is a monthly average, so the spread uses the
latest COMPLETED month's BAA value (lagged one month); DGS2/DGS10 are
daily FRED series ffill-aligned to the SPY calendar. Execution: next
trading day close (Tactfolio uses same-day close; noted deviation).
Window: 2010-02 -> 2026-11 (TQQQ listed 2010-02-11). COUNT TRADES FIRST:
if state switches < 100, verdict is blocked and the full backtest is not run.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns

def next_td(idx, d):
    i = idx.searchsorted(d, side="right")
    return idx[min(i, len(idx) - 1)]

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

spy_px = load("SPY")
qqq = load("QQQ")
px = {t: load(t) for t in ["TQQQ", "QLD", "BIL"]}
cal = spy_px.index

dgs2 = pd.read_csv("fred_DGS2.csv", index_col=0, parse_dates=True)["DGS2"].reindex(cal).ffill()
dgs10 = pd.read_csv("fred_DGS10.csv", index_col=0, parse_dates=True)["DGS10"].reindex(cal).ffill()
baa = pd.read_csv("fred_BAA.csv", index_col=0, parse_dates=True)["BAA"]
baa_me = baa.resample("M").last()  # value for month m, indexed month-end
baa_daily = baa_me.reindex(cal, method="ffill")  # during month m: month m-1 value
spread = baa_daily - dgs10

g1 = (dgs2 - dgs2.shift(63)) <= 0.4
g2 = spread < spread.rolling(126).mean()
qqq_r = qqq.pct_change().reindex(cal)
crash = qqq_r < (qqq_r.rolling(63).mean() - 2 * qqq_r.rolling(63).std(ddof=1))
crash_21 = crash.rolling(21).max().fillna(0).astype(bool)  # any crash in past 21 td

state = pd.Series(index=cal, dtype=object)
state[(g1 & g2)] = "TQQQ"
mask = ~(g1 & g2) & (~crash_21)
state[mask] = "QLD"
state[state.isna()] = "BIL"
state = state.fillna("BIL")
# warmup: gates need 126 trading days of spread + 63 of DGS2/QQQ; hold nothing
# (stay out) until all inputs are computable
valid = (spread.rolling(126).mean().notna()
         & dgs2.shift(63).notna()
         & qqq_r.rolling(63).std(ddof=1).notna())
decisions = state[valid & (cal >= pd.Timestamp("2010-02-11"))]
print("decisions:", len(decisions), decisions.index.min().date(), "->", decisions.index.max().date())
print("state counts:", decisions.value_counts().to_dict())
switches = int((decisions != decisions.shift(1)).sum() - 1)
print("state switches:", switches)
if switches < 100:
    print("BLOCKED: switches < 100")
    out = {"id": "r17-credit-rates", "window": "2010-02->2026-11", "legs": switches,
           "blocked": True, "compliant": False,
           "note": "daily state machine switches %d times (<100) -> blocked" % switches,
           "state_counts": {str(k): int(v) for k, v in decisions.value_counts().items()},
           "screen": None, "holdout": None, "bear": None, "full": None}
    print(json.dumps(out, indent=2, ensure_ascii=False))
    json.dump(out, open("results_credit_rates.json", "w"), indent=2, ensure_ascii=False)
    raise SystemExit(0)

# --- full backtest (only if switches >= 100) ---
dret = {t: s.pct_change().reindex(cal).fillna(0.0) for t, s in px.items()}
strat_daily = pd.Series(index=cal, dtype=float)
cost_day = {}
prev = None
legs = 0
dec_list = list(decisions.items())
for i, (d, st) in enumerate(dec_list):
    if st != prev:
        legs += 1
    exec_day = next_td(cal, d)
    if prev is not None and st != prev:
        cost_day[exec_day] = 2 * 0.0005  # full switch: sell old 100%, buy new 100%
    nxt_d = dec_list[i + 1][0] if i + 1 < len(dec_list) else pd.Timestamp("2026-11-30")
    nxt_exec = next_td(cal, nxt_d)
    days = cal[(cal > exec_day) & (cal <= nxt_exec)]
    for dd in days:
        strat_daily.loc[dd] = dret[st].loc[dd]
    prev = st
strat_daily = strat_daily.dropna()
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c
strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy_px.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
print("months:", len(strat_m))
out = report("r17-credit-rates", strat_daily, strat_m, 12, spy_px, spy_m, legs,
             "2010-02->2026-11")
out["state_counts"] = {str(k): int(v) for k, v in decisions.value_counts().items()}
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_credit_rates.json", "w"), indent=2, ensure_ascii=False)
