"""Batch3 KF corners + Batch4 monthly. See PRE_REGISTER_batch2.md"""
import io, zipfile, urllib.request
import numpy as np, pandas as pd
import common_bt as cb

def kf_csv(name):
    url = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/%s_CSV.zip" % name
    data = urllib.request.urlopen(url, timeout=60).read()
    z = zipfile.ZipFile(io.BytesIO(data))
    txt = z.read(z.namelist()[0]).decode("utf-8", "ignore")
    lines = txt.splitlines()
    # find first header line containing a comma and starting with ','
    start = next(i for i, l in enumerate(lines) if l.startswith(","))
    rows = []
    for l in lines[start+1:]:
        parts = [p.strip() for p in l.split(",")]
        if len(parts) < 2 or not parts[0].isdigit() or len(parts[0]) != 6:
            if rows: break
            continue
        rows.append(parts)
    header = [h.strip() for h in lines[start].split(",")[1:]]
    df = pd.DataFrame(rows, columns=["ym"] + header[:len(rows[0])-1])
    df.index = pd.PeriodIndex(pd.to_datetime(df["ym"], format="%Y%m"), freq="M")
    df = df.drop(columns=["ym"]).apply(pd.to_numeric, errors="coerce") / 100.0
    df = df.replace(-0.9999, np.nan)
    print(name, df.shape, df.index[0], df.index[-1], list(df.columns)[:6])
    return df

# SPY monthly for benchmark
panel_spy = cb.load_panel(["SPY"], start="2005-01-01", end="2026-12-17")
spy_m = cb.to_monthly(panel_spy["SPY"].pct_change().dropna())

def finish_ls(rid, ls_gross, meta):
    """ls_gross monthly Period series. Cost: 2 legs full turnover monthly + borrow."""
    ls = ls_gross.loc["2006-01":"2026-10"].dropna()
    idx = ls.index.intersection(spy_m.index); ls = ls.loc[idx]; spy = spy_m.loc[idx]
    strat = {}
    for bps in (5, 10, 20):
        strat[bps] = ls - 2 * bps / 10000 - 0.005 / 12
    bear = cb.bear_mask_monthly(panel_spy["SPY"], list(idx))
    out = cb.run_gate(strat[5], spy, freq="M", self_financing=False,
                      strat_by_cost={10: strat[10], 20: strat[20]},
                      turnover_per_year=24.0, bear=bear, has_short=True)
    out = cb.add_bear(out, strat[5], spy, bear)
    out["legs"] = int(2 * len(idx)); out["cash_convention"] = "official LS, rebate=0 (self_financing=False), cash leg 0"
    print("\n===", rid); cb.summarize(out)
    cb.write_results("results_%s.json" % rid, out, meta)
    return out

specs = [
    ("r656", "25_Portfolios_5x5", "SMALL HiBM", "BIG LoBM"),
    ("r657", "25_Portfolios_ME_OP_5x5", "SMALL HiOP", "BIG LoOP"),
    ("r658", "25_Portfolios_ME_INV_5x5", "SMALL LoINV", "BIG HiINV"),
    ("r659", "25_Portfolios_BEME_OP_5x5", "HiBM HiOP", "LoBM LoOP"),
    ("r660", "25_Portfolios_OP_INV_5x5", "HiOP LoINV", "LoOP HiINV"),
]
cache = {}
for rid, fname, lo, hi in specs:
    if fname not in cache: cache[fname] = kf_csv(fname)
    df = cache[fname]
    cols = {c.upper(): c for c in df.columns}
    print(rid, "cols sample", list(df.columns))
    lo_c = cols.get(lo.upper()); hi_c = cols.get(hi.upper())
    if lo_c is None or hi_c is None:
        print("MISSING", rid, lo, hi); continue
    finish_ls(rid, df[lo_c] - df[hi_c], {"id": rid, "file": fname, "long": lo, "short": hi})

for rid, fname in (("r661", "Portfolios_Formed_on_E-P"), ("r662", "Portfolios_Formed_on_CF-P"),
                   ("r663", "Portfolios_Formed_on_BETA")):
    df = kf_csv(fname)
    print(rid, list(df.columns))
    # decile columns: first block usually 'Lo 10' ... 'Hi 10' VW
    cols = list(df.columns)
    lo_c = next((c for c in cols if c.lower().startswith("lo")), cols[0])
    hi_c = next((c for c in cols if c.lower().startswith("hi")), cols[9])
    if rid == "r663":
        finish_ls(rid, df[lo_c] - df[hi_c], {"id": rid, "file": fname, "long": lo_c, "short": hi_c})
    else:
        finish_ls(rid, df[hi_c] - df[lo_c], {"id": rid, "file": fname, "long": hi_c, "short": lo_c})

# ---------- Batch4 monthly ----------
def run_monthly(panel, weights, spy_close):
    out = {}; legs = turnover = None
    for bps in (5, 10, 20):
        daily, to, lg = cb.strat_daily(panel, weights, cost_bps=bps)
        out[bps] = cb.to_monthly(daily); legs, turnover = lg, to
    spy_m = cb.to_monthly(spy_close.pct_change().dropna())
    idx = out[5].index.intersection(spy_m.index)
    first_dec = weights.index[0]
    idx = [p for p in idx if p.end_time > first_dec + pd.Timedelta(days=20)]
    strat = {k: v.loc[idx] for k, v in out.items()}
    return strat, spy_m.loc[idx], legs, turnover / (len(idx)/12)

def finish_monthly(rid, panel, weights, meta, has_short=False):
    strat, spy, legs, tpy = run_monthly(panel, weights, panel["SPY"])
    bear = cb.bear_mask_monthly(panel["SPY"], list(strat[5].index))
    out = cb.run_gate(strat[5], spy, freq="M", strat_by_cost={10: strat[10], 20: strat[20]},
                      turnover_per_year=tpy, bear=bear, has_short=has_short)
    out = cb.add_bear(out, strat[5], spy, bear)
    out["legs"] = int(legs); out["cash_convention"] = "CASH=max(0,1-long)"
    print("\n===", rid, "legs", legs); cb.summarize(out)
    cb.write_results("results_%s.json" % rid, out, meta)
    return out

# r664 RAA
import urllib.request as ur
unrate_raw = ur.urlopen("https://fred.stlouisfed.org/graph/fredgraph.csv?id=UNRATE&cosd=2005-01-01", timeout=60).read().decode()
u = pd.read_csv(io.StringIO(unrate_raw), parse_dates=["observation_date"], index_col="observation_date")["UNRATE"]
print("UNRATE", u.index[0], u.index[-1], len(u))
UNI = ["QQQ", "IWN", "GLD", "IEF", "TLT", "VWO", "BND", "SPY"]
panel = cb.load_panel(UNI, start="2006-01-01", end="2026-12-17")
me = panel.resample("M").last()
def mom13612w(t, d):
    s = me[t].loc[:d].dropna()
    if len(s) < 13: return np.nan
    r = [s.iloc[-1] / s.iloc[-1-k] - 1 for k in (1, 3, 6, 12)]
    return (12*r[0] + 4*r[1] + 2*r[2] + r[3]) / 19
rows = {}
for d in me.index:
    if d < pd.Timestamp("2008-01-31"): continue
    # UNRATE available with 1-month lag: value for month d-1 known at end of d (approx)
    u_lag = u.loc[:d - pd.offsets.MonthEnd(1)]
    if len(u_lag) < 13: continue
    unemp_up = u_lag.iloc[-1] > u_lag.iloc[-13]
    canary_neg = (mom13612w("VWO", d) <= 0) or (mom13612w("BND", d) <= 0)
    if unemp_up and canary_neg:
        w = {"IEF": .5, "TLT": .5}
    else:
        w = {t: .2 for t in ["QQQ", "IWN", "GLD", "IEF", "TLT"]}
    rows[d] = w
W = pd.DataFrame(rows).T.fillna(0.0)
for t in UNI:
    if t not in W: W[t] = 0.0
print("r664 weights", W.shape, "defensive months", int((W["QQQ"] == 0).sum()))
finish_monthly("r664", panel, W[UNI], {"id": "r664"})

# r665 MNA/SPY, r666 PFF/SPY
for rid, t in (("r665", "MNA"), ("r666", "PFF")):
    p = cb.load_panel([t, "SPY"], start="2006-01-01", end="2026-12-17")
    mep = p.resample("M").last().dropna()
    W = pd.DataFrame({t: 1.0, "SPY": -1.0}, index=mep.index)
    finish_monthly(rid, p, W, {"id": rid}, has_short=True)

# r667 Gerd Kommer proxy
UNI7 = ["ACWI", "HYG", "EMB", "DBC", "GLD", "SPY"]
p = cb.load_panel(UNI7, start="2006-01-01", end="2026-12-17")
mep = p[UNI7[:5]].resample("M").last().dropna()
W = pd.DataFrame({"ACWI": .60, "HYG": .15, "EMB": .15, "DBC": .05, "GLD": .05, "SPY": 0.0}, index=mep.index)
finish_monthly("r667", p, W, {"id": "r667"})
