"""INDEPENDENT recheck of r11-fx-mom-12m (2026-11-06 round).
Written from scratch: does NOT import lib.py. Recomputes the momentum
strategy from the raw FRED CSVs + SPY daily CSV and re-derives screen /
holdout / bear Sharpe, cumulative returns and leg count. Values must match
results_fx.json to 3 decimals.
"""
import pandas as pd, numpy as np, json

COST = 0.0005

def sh(r, f):
    r = pd.Series(r).dropna()
    return float(r.mean() / r.std(ddof=1) * np.sqrt(f))

def fred(s):
    v = pd.read_csv(f"fred_{s}.csv", index_col=0, parse_dates=True).iloc[:, 0]
    return v.replace(".", np.nan).astype(float)

SPOT = {"EUR": ("DEXUSEU", 1), "GBP": ("DEXUSUK", 1), "AUD": ("DEXUSAL", 1),
        "NZD": ("DEXUSNZ", 1), "JPY": ("DEXJPUS", 0), "CHF": ("DEXSZUS", 0),
        "CAD": ("DEXCAUS", 0), "SEK": ("DEXSDUS", 0), "NOK": ("DEXNOUS", 0)}
spot = {}
for c, (s, d) in SPOT.items():
    v = fred(s)
    spot[c] = v if d else 1.0 / v
RATES = {"USD": "IR3TIB01USM156N", "EUR": "IR3TIB01DEM156N", "JPY": "IR3TIB01JPM156N",
         "GBP": "IR3TIB01GBM156N", "CHF": "IR3TIB01CHM156N", "CAD": "IR3TIB01CAM156N",
         "AUD": "IR3TIB01AUM156N", "NZD": "IR3TIB01NZM156N", "SEK": "IR3TIB01SEM156N",
         "NOK": "IR3TIB01NOM156N"}
rates = {}
for c, s in RATES.items():
    v = fred(s) / 100.0
    idx = pd.date_range(v.index[0], pd.Timestamp("2026-10-01"), freq="MS")
    rates[c] = v.reindex(idx).ffill(limit=2)

CCYS = list(SPOT)
me = {}
for c in CCYS:
    s = spot[c].dropna().resample("M").last()
    s.index = s.index.to_period("M")
    me[c] = s

# monthly total returns (spot + carry) 1999-03..2026-10
tot = {c: {} for c in CCYS}
for m in pd.period_range("1999-03", "2026-10", freq="M"):
    pm = m - 1
    rus = rates["USD"].get(pd.Timestamp(pm.year, pm.month, 1), np.nan)
    for c in CCYS:
        r = rates[c].get(pd.Timestamp(pm.year, pm.month, 1), np.nan)
        try:
            sr = me[c].loc[m] / me[c].loc[pm] - 1
        except KeyError:
            continue
        if pd.notna(sr) and pd.notna(r) and pd.notna(rus):
            tot[c][m] = sr + (r - rus) / 12.0
tot = {c: pd.Series(v).sort_index() for c, v in tot.items()}

mrets, drets, legs = [], {}, 0
pl, ps = set(), set()
for m in pd.period_range("2006-01", "2026-10", freq="M"):
    pm = m - 1
    rus = rates["USD"].get(pd.Timestamp(pm.year, pm.month, 1), np.nan)
    sig = {c: rates[c].get(pd.Timestamp(pm.year, pm.month, 1), np.nan) - rus
           for c in CCYS}
    sig = {c: v for c, v in sig.items() if pd.notna(v)}
    form = {}
    for c in CCYS:
        w = pd.period_range(m - 13, m - 2, freq="M")
        s = tot[c].reindex(w)
        if not s.isna().any():
            form[c] = float((1 + s).prod() - 1)
    rk = sorted(form.items(), key=lambda kv: kv[1])
    sh_set, ln_set = set(x for x, _ in rk[:3]), set(x for x, _ in rk[-3:])
    ch = len(ln_set.symmetric_difference(pl)) + len(sh_set.symmetric_difference(ps))
    legs += ch
    rm = 0.0
    for c in ln_set:
        rm += (me[c].loc[m] / me[c].loc[pm] - 1 + sig[c] / 12.0) / 3.0
    for c in sh_set:
        rm -= (me[c].loc[m] / me[c].loc[pm] - 1 + sig[c] / 12.0) / 3.0
    rm -= ch / 3.0 * COST
    mrets.append((pd.Timestamp(m.year, m.month, 1) + pd.offsets.MonthEnd(0), rm))
    d0, d1 = pd.Timestamp(m.year, m.month, 1), m.end_time
    sgn = {c: 1 for c in ln_set}; sgn.update({c: -1 for c in sh_set})
    days = sorted(set().union(*[set(spot[c].dropna().loc[d0:d1].index) for c in sgn]))
    for d in days:
        rd = 0.0
        for c, sgn_v in sgn.items():
            srs = spot[c].dropna()
            if d not in srs.index:
                continue
            pos = srs.index.get_loc(d)
            if pos == 0:
                continue
            ntd = max(len(srs.loc[d0:d1]), 1)
            rd += sgn_v * (srs.loc[d] / srs.loc[srs.index[pos - 1]] - 1 + sig[c] / 12.0 / ntd) / 3.0
        if d == days[0]:
            rd -= ch / 3.0 * COST
        drets[d] = rd
    pl, ps = ln_set, sh_set

mret = pd.Series(dict(mrets)).sort_index()
dret = pd.Series(drets).sort_index()
spy = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
spy_r = spy.pct_change()
spy_m = (1 + spy_r.loc[mret.index[0]:mret.index[-1]]).resample("M").prod() - 1
spy_m = spy_m.loc[mret.index]
n = len(mret); k = int(n * 0.8)
scr_s, hol_s = mret.iloc[:k], mret.iloc[k:]
scr_b, hol_b = spy_m.iloc[:k], spy_m.iloc[k:]
# bear: SPY drawdown >=20% days within window
pxw = spy.loc[mret.index[0]:mret.index[-1]]
dd = pxw / pxw.cummax() - 1
bear_days = dd[dd <= -0.20].index
sb = dret.loc[dret.index.intersection(bear_days)]
bb = spy_r.loc[sb.index]  # paired: SPY on the same days the strategy traded
out = {
    "n_months": n, "legs": legs,
    "screen_strat": sh(scr_s, 12), "screen_spy": sh(scr_b, 12),
    "screen_gate": max(0.6, sh(scr_b, 12) + 0.5),
    "holdout_strat": sh(hol_s, 12), "holdout_spy": sh(hol_b, 12),
    "holdout_gate": max(0.6, sh(hol_b, 12) + 0.5),
    "bear_strat": sh(sb, 252), "bear_spy": sh(bb, 252), "bear_n": len(sb),
    "full_strat": sh(mret, 12), "full_spy": sh(spy_m, 12),
    "cum_strat": float((1 + mret).prod() - 1), "cum_spy": float((1 + spy_m).prod() - 1),
}
print(json.dumps(out, indent=1))
ref = json.load(open("results_fx.json"))["r11-fx-mom-12m"]
print("--- comparison vs lib-based results (must match to 3dp) ---")
pairs = [("screen_strat", ref["screen"]["strat_sharpe"]), ("screen_gate", ref["screen"]["gate"]),
         ("holdout_strat", ref["holdout"]["strat_sharpe"]), ("holdout_gate", ref["holdout"]["gate"]),
         ("bear_strat", ref["bear"]["strat_sharpe"]), ("bear_spy", ref["bear"]["spy_sharpe"]),
         ("full_strat", ref["full"]["strat_sharpe"]), ("full_spy", ref["full"]["spy_sharpe"]),
         ("cum_strat", ref["full"]["strat_cum"]), ("cum_spy", ref["full"]["spy_cum"])]
ok = True
for key, rv in pairs:
    match = abs(out[key] - rv) < 0.0005
    ok &= match
    print(f"{key}: independent={out[key]:.4f} lib={rv:.4f} match={match}")
print("legs:", out["legs"], "vs", ref["legs"], "match:", out["legs"] == ref["legs"])
print("ALL MATCH:", ok and out["legs"] == ref["legs"])
json.dump(out, open("recheck_fx_mom.json", "w"), indent=1, default=str)
