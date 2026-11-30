"""2026-11-06 round backtest: r11-fx-mom-12m + r11-fx-carry-mom.
Pre-registered in PRE_REGISTER.md section 2-01/02.
G10 FX momentum 12-1m formation (long top3 / short bottom3, monthly) and
50/50 combo with r10-style carry. Data: FRED DEX* spot + IR3TIB01* 3M rates
(same files as 11-05 round). Window 2006-01->2026-10.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import *

def load_fred(series):
    s = pd.read_csv(f"fred_{series}.csv", index_col=0, parse_dates=True).iloc[:, 0]
    s = s.replace(".", np.nan).astype(float)
    return s

SPOT_DEF = {"EUR": ("DEXUSEU", True), "GBP": ("DEXUSUK", True), "AUD": ("DEXUSAL", True),
            "NZD": ("DEXUSNZ", True), "JPY": ("DEXJPUS", False), "CHF": ("DEXSZUS", False),
            "CAD": ("DEXCAUS", False), "SEK": ("DEXSDUS", False), "NOK": ("DEXNOUS", False)}
spot = {}
for ccy, (s, direct) in SPOT_DEF.items():
    v = load_fred(s)
    spot[ccy] = v if direct else 1.0 / v

RATE_DEF = {"USD": "IR3TIB01USM156N", "EUR": "IR3TIB01DEM156N", "JPY": "IR3TIB01JPM156N",
            "GBP": "IR3TIB01GBM156N", "CHF": "IR3TIB01CHM156N", "CAD": "IR3TIB01CAM156N",
            "AUD": "IR3TIB01AUM156N", "NZD": "IR3TIB01NZM156N", "SEK": "IR3TIB01SEM156N",
            "NOK": "IR3TIB01NOM156N"}
rates = {}
for ccy, s in RATE_DEF.items():
    v = load_fred(s) / 100.0
    full_idx = pd.date_range(v.index[0], pd.Timestamp("2026-10-01"), freq="MS")
    rates[ccy] = v.reindex(full_idx).ffill(limit=2)

CCYS = ["EUR", "JPY", "GBP", "CHF", "CAD", "AUD", "NZD", "SEK", "NOK"]

me_spot = {}
for c in CCYS:
    s = spot[c].dropna()
    me = s.resample("M").last()
    me.index = me.index.to_period("M")
    me_spot[c] = me

# ---- monthly total return per currency (spot + carry accrual), from 1999-03 ----
months_all = pd.period_range("1999-03", "2026-10", freq="M")
tot = {c: {} for c in CCYS}   # ccy -> {Period: total return}
for m in months_all:
    pm = m - 1
    r_us = rates["USD"].get(pd.Timestamp(pm.year, pm.month, 1), np.nan)
    for c in CCYS:
        r = rates[c].get(pd.Timestamp(pm.year, pm.month, 1), np.nan)
        try:
            sr = me_spot[c].loc[m] / me_spot[c].loc[pm] - 1
        except KeyError:
            continue
        if pd.notna(sr) and pd.notna(r) and pd.notna(r_us):
            tot[c][m] = sr + (r - r_us) / 12.0
tot = {c: pd.Series(v).sort_index() for c, v in tot.items()}

spy_px = load_daily("SPY")
spy_daily_ret = spy_px.pct_change()

def run_strategy(kind):
    """kind: 'mom' or 'carry'. Returns (monthly Series, daily Series, legs, diag)."""
    months = pd.period_range("2006-01", "2026-10", freq="M")
    monthly_rets, daily_rets, legs, diag = [], {}, 0, []
    prev_long, prev_short = set(), set()
    for m in months:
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
        if kind == "carry":
            ranked = sorted(sig.items(), key=lambda kv: kv[1])
        else:  # mom: 12-1m formation total return, months m-13..m-2
            form = {}
            for c in CCYS:
                w = pd.period_range(m - 13, m - 2, freq="M")
                s = tot[c].reindex(w)
                if s.isna().any():
                    continue
                form[c] = float((1 + s).prod() - 1)
            if len(form) < 7:
                diag.append((str(m), "skip: only %d formation" % len(form)))
                continue
            ranked = sorted(form.items(), key=lambda kv: kv[1])
        short_set = set([c for c, _ in ranked[:3]])
        long_set = set([c for c, _ in ranked[-3:]])
        ch = len(long_set.symmetric_difference(prev_long)) + len(short_set.symmetric_difference(prev_short))
        legs += ch
        r_m = 0.0
        for c in long_set:
            spot_ret = me_spot[c].loc[m] / me_spot[c].loc[pm] - 1
            r_m += (spot_ret + sig[c] / 12.0) / 3.0
        for c in short_set:
            spot_ret = me_spot[c].loc[m] / me_spot[c].loc[pm] - 1
            r_m -= (spot_ret + sig[c] / 12.0) / 3.0
        r_m -= ch * (1.0 / 3.0) * COST
        monthly_rets.append((pd.Timestamp(m.year, m.month, 1) + pd.offsets.MonthEnd(0), r_m))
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
                r_d -= ch * (1.0 / 3.0) * COST
            daily_rets[d] = r_d
        prev_long, prev_short = long_set, short_set
    mret = pd.Series({d: v for d, v in monthly_rets}).sort_index()
    dret = pd.Series(daily_rets).sort_index()
    return mret, dret, legs, diag

results = {}
for kind, tag in [("mom", "r11-fx-mom-12m"), ("carry", "r11-fx-carry-g10-2006")]:
    mret, dret, legs, diag = run_strategy(kind)
    spy_m = monthly_returns(spy_daily_ret.loc[mret.index[0]:mret.index[-1]])
    common = mret.index.intersection(spy_m.index)
    mret, spy_m = mret.loc[common], spy_m.loc[common]
    rep = report(tag, dret, mret, 12, spy_px.loc[mret.index[0]:mret.index[-1]],
                 spy_m, legs, f"{mret.index[0].date()}→{mret.index[-1].date()}")
    rep["detail"] = {"n_months": int(len(mret)), "skipped": diag[:5]}
    results[tag] = rep
    if kind == "mom":
        mom_m, mom_d, mom_legs = mret, dret, legs
    else:
        car_m, car_d, car_legs = mret, dret, legs
    print(tag, "months:", len(mret), "legs:", legs, "screen:",
          rep["screen"]["strat_sharpe"], "/", rep["screen"]["gate"],
          "holdout:", rep["holdout"]["strat_sharpe"], "/", rep["holdout"]["gate"],
          "bear:", rep["bear"]["strat_sharpe"], "vs", rep["bear"]["spy_sharpe"])

# combo 50/50 (each leg at half notional -> monthly/daily = average of costed series)
combo_m = 0.5 * mom_m + 0.5 * car_m
combo_d = 0.5 * mom_d + 0.5 * car_d
spy_m = monthly_returns(spy_daily_ret.loc[combo_m.index[0]:combo_m.index[-1]])
common = combo_m.index.intersection(spy_m.index)
combo_m, spy_m = combo_m.loc[common], spy_m.loc[common]
rep = report("r11-fx-carry-mom", combo_d, combo_m, 12,
             spy_px.loc[combo_m.index[0]:combo_m.index[-1]], spy_m,
             mom_legs + car_legs, f"{combo_m.index[0].date()}→{combo_m.index[-1].date()}")
rep["detail"] = {"mom_legs": int(mom_legs), "carry_legs": int(car_legs)}
results["r11-fx-carry-mom"] = rep
print("r11-fx-carry-mom", "months:", len(combo_m), "legs:", mom_legs + car_legs,
      "screen:", rep["screen"]["strat_sharpe"], "/", rep["screen"]["gate"],
      "holdout:", rep["holdout"]["strat_sharpe"], "/", rep["holdout"]["gate"],
      "bear:", rep["bear"]["strat_sharpe"], "vs", rep["bear"]["spy_sharpe"])
json.dump(results, open("results_fx.json", "w"), indent=1, default=str)
print(json.dumps(results, indent=1, default=str))
