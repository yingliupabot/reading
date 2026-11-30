"""2026-11-05 round backtest: r10-fx-carry-g10.
Pre-registered in PRE_REGISTER.md §2-03.
G10 carry: long top-3 / short bottom-3 by (r_foreign - r_US), prior-month-end
3M interbank rates (FRED IR3TIB01*), monthly. Fixes the r2-fx-momentum
same-month-rate lookahead by using prior-month rates for both ranking and accrual.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import *

# ---- spot: USD per 1 unit of foreign currency ----
def load_fred(series):
    s = pd.read_csv(f"fred_{series}.csv", index_col=0, parse_dates=True).iloc[:, 0]
    s = s.replace(".", np.nan).astype(float)
    return s

SPOT_DEF = {  # (fred series, usd_per_unit?)
    "EUR": ("DEXUSEU", True),
    "GBP": ("DEXUSUK", True),
    "AUD": ("DEXUSAL", True),
    "NZD": ("DEXUSNZ", True),
    "JPY": ("DEXJPUS", False),
    "CHF": ("DEXSZUS", False),
    "CAD": ("DEXCAUS", False),
    "SEK": ("DEXSDUS", False),
    "NOK": ("DEXNOUS", False),
}
spot = {}
for ccy, (s, direct) in SPOT_DEF.items():
    v = load_fred(s)
    spot[ccy] = v if direct else 1.0 / v

# ---- 3M rates (monthly, value dated 1st of month), in percent ----
RATE_DEF = {"USD": "IR3TIB01USM156N", "EUR": "IR3TIB01DEM156N", "JPY": "IR3TIB01JPM156N",
            "GBP": "IR3TIB01GBM156N", "CHF": "IR3TIB01CHM156N", "CAD": "IR3TIB01CAM156N",
            "AUD": "IR3TIB01AUM156N", "NZD": "IR3TIB01NZM156N", "SEK": "IR3TIB01SEM156N",
            "NOK": "IR3TIB01NOM156N"}
rates = {}
for ccy, s in RATE_DEF.items():
    # forward-fill up to 2 months (see SUPPLEMENT_PRE_REGISTER.md: US 2020-04 1-month gap;
    # JPY/AUD end 2026-08; GBP stopped updating 2026-01 and is excluded after 2 months).
    # reindex to a complete monthly grid first so trailing missing months can be filled.
    v = load_fred(s) / 100.0
    full_idx = pd.date_range(v.index[0], pd.Timestamp("2026-10-01"), freq="MS")
    rates[ccy] = v.reindex(full_idx).ffill(limit=2)

CCYS = ["EUR", "JPY", "GBP", "CHF", "CAD", "AUD", "NZD", "SEK", "NOK"]

# month-end spot, indexed by Period('M')
me_spot = {}
for c in CCYS:
    s = spot[c].dropna()
    me = s.resample("M").last()
    me.index = me.index.to_period("M")
    me_spot[c] = me

months = pd.period_range("1999-03", "2026-10", freq="M")  # holding months
spy_px = load_daily("SPY")
spy_daily_ret = spy_px.pct_change()

monthly_rets, legs, diag = [], 0, []
prev_long, prev_short = set(), set()
daily_rets = {}
for m in months:
    # rates observed at end of prior month = FRED value dated 1st of prior month
    pm = m - 1
    r_us = rates["USD"].get(pd.Timestamp(pm.year, pm.month, 1), np.nan)
    sig = {}
    for c in CCYS:
        r = rates[c].get(pd.Timestamp(pm.year, pm.month, 1), np.nan)
        if pd.notna(r) and pd.notna(r_us):
            sig[c] = r - r_us
    if len(sig) < 7:
        diag.append((str(m), "skip: only %d currencies" % len(sig)))
        continue
    ranked = sorted(sig.items(), key=lambda kv: kv[1])
    short_set = set([c for c, _ in ranked[:3]])
    long_set = set([c for c, _ in ranked[-3:]])
    # legs: position changes vs previous month (each open/close = 1 leg)
    ch = len(long_set.symmetric_difference(prev_long)) + len(short_set.symmetric_difference(prev_short))
    legs += ch
    # monthly return
    r_m = 0.0
    for c in long_set:
        spot_ret = me_spot[c].loc[m] / me_spot[c].loc[pm] - 1
        r_m += (spot_ret + sig[c] / 12.0) / 3.0
    for c in short_set:
        spot_ret = me_spot[c].loc[m] / me_spot[c].loc[pm] - 1
        r_m -= (spot_ret + sig[c] / 12.0) / 3.0
    # cost: each changed leg trades 1/3 of one side's notional
    r_m -= ch * (1.0 / 3.0) * COST
    monthly_rets.append((pd.Timestamp(m.year, m.month, 1) + pd.offsets.MonthEnd(0), r_m))
    # daily returns within the month (for bear segment): spot daily + accrual spread evenly
    d0 = pd.Timestamp(m.year, m.month, 1)
    d1 = m.end_time
    sgn = {c: 1 for c in long_set}; sgn.update({c: -1 for c in short_set})
    full = {c: spot[c].dropna() for c in sgn}
    days = sorted(set().union(*[set(full[c].loc[d0:d1].index) for c in sgn]))
    for d in days:
        r_d = 0.0
        for c, s in sgn.items():
            srs = full[c]
            if d not in srs.index:
                continue
            pos = srs.index.get_loc(d)
            if pos == 0:
                continue
            prev_d = srs.index[pos - 1]
            ntd = max(len(srs.loc[d0:d1]), 1)
            r_d += s * (srs.loc[d] / srs.loc[prev_d] - 1 + sig[c] / 12.0 / ntd) / 3.0
        if d == days[0]:
            r_d -= ch * (1.0 / 3.0) * COST  # rebalance cost on first holding day
        daily_rets[d] = r_d
    prev_long, prev_short = long_set, short_set

print("DEBUG sample:", monthly_rets[:2], "key type:", type(monthly_rets[0][0]))
mret = pd.Series({d: v for d, v in monthly_rets}).sort_index()
print("DEBUG mret len:", len(mret), "spy_m len will follow")
dret = pd.Series(daily_rets).sort_index()
print("DEBUG monthly_rets:", len(monthly_rets), "daily_rets:", len(daily_rets), "diag:", diag[:3], "legs:", legs)
spy_m = monthly_returns(spy_daily_ret.loc[mret.index[0]:mret.index[-1]])
common = mret.index.intersection(spy_m.index)
mret, spy_m = mret.loc[common], spy_m.loc[common]
rep = report("r10-fx-carry-g10", dret, mret, 12, spy_px.loc[mret.index[0]:mret.index[-1]],
             spy_m, legs, f"{mret.index[0].date()}→{mret.index[-1].date()}")
rep["detail"] = {"n_months": int(len(mret)), "skipped": diag[:5],
                 "currencies": CCYS}
print(json.dumps(rep, indent=1, default=str))
json.dump({rep["id"]: rep}, open("results_carry.json", "w"), indent=1, default=str)
