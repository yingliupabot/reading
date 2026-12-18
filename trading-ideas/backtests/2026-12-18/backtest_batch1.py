"""Batch1 backlog unlock: r427/r428 CAA, r504 GS Momentum Builder. See PRE_REGISTER_batch1.md"""
import json, numpy as np, pandas as pd
from scipy.optimize import minimize
import common_bt as cb

def month_ends(panel):
    return panel.resample("M").last()

def run_monthly(panel, weights, spy_close):
    """weights indexed by month-end decision date; returns dict cost->monthly strat, spy monthly, legs, turnover/yr"""
    out = {}
    legs = turnover = None
    for bps in (5, 10, 20):
        daily, to, lg = cb.strat_daily(panel, weights, cost_bps=bps)
        out[bps] = cb.to_monthly(daily)
        legs, turnover = lg, to
    spy_m = cb.to_monthly(spy_close.pct_change().dropna())
    # align: strat months fully after first decision
    idx = out[5].index.intersection(spy_m.index)
    # drop first partial month
    first_dec = weights.index[0]
    idx = [p for p in idx if p.end_time > first_dec + pd.Timedelta(days=20)]
    strat = {k: v.loc[idx] for k, v in out.items()}
    spy = spy_m.loc[idx]
    yrs = len(idx) / 12
    return strat, spy, legs, turnover / yrs

def finish(rid, panel, weights, meta):
    strat, spy, legs, tpy = run_monthly(panel, weights, panel["SPY"])
    bear = cb.bear_mask_monthly(panel["SPY"], list(strat[5].index))
    out = cb.run_gate(strat[5], spy, freq="M", strat_by_cost={10: strat[10], 20: strat[20]},
                      turnover_per_year=tpy, bear=bear)
    out = cb.add_bear(out, strat[5], spy, bear)
    out["legs"] = int(legs); out["cash_convention"] = "long-only, CASH=max(0,1-long)"
    print("\n===", rid, "legs", legs, "turnover/yr %.2f" % tpy)
    cb.summarize(out)
    cb.write_results("results_%s.json" % rid, out, meta)
    return out

# ---------- CAA ----------
UNI = ["SPY", "EFA", "EEM", "QQQ", "EWJ", "HYG", "IEF", "BIL"]
panel = cb.load_panel(UNI, start="2006-01-01", end="2026-12-17")
me = month_ends(panel)
mret = me.pct_change()
dret = panel.pct_change()

def caa_weights(tv):
    rows = {}
    for d in me.index:
        hist_m = mret.loc[:d].dropna()
        if len(hist_m) < 13: continue
        mu = np.array([np.mean([me[t].loc[:d].iloc[-1] / me[t].loc[:d].iloc[-1 - k] - 1
                                for k in (1, 3, 6, 12)]) for t in UNI])
        dr = dret.loc[:d].tail(252).dropna()
        if len(dr) < 200: continue
        Sig = np.cov(dr[UNI].values.T) * 252
        bounds = [(0, 0.25) if t not in ("IEF", "BIL") else (0, 1) for t in UNI]
        cons = [{"type": "eq", "fun": lambda w: w.sum() - 1}]
        best = None
        for lam in np.concatenate([[0], np.logspace(-3, 3, 61)]):
            r = minimize(lambda w: -(mu @ w - lam * w @ Sig @ w), np.ones(8) / 8,
                         bounds=bounds, constraints=cons, method="SLSQP")
            if not r.success: continue
            vol = np.sqrt(r.x @ Sig @ r.x)
            score = abs(vol - tv)
            if best is None or score < best[0]: best = (score, r.x, vol)
        rows[d] = best[1]
    W = pd.DataFrame(rows, index=UNI).T
    W.columns = UNI
    return W

for rid, tv in (("r427", 0.05), ("r428", 0.10)):
    W = caa_weights(tv)
    print(rid, "weights", W.shape, W.index[0].date(), W.index[-1].date(),
          "avg", W.mean().round(3).to_dict())
    finish(rid, panel, W, {"id": rid, "tv": tv, "universe": UNI})

# ---------- GS Momentum Builder ----------
UNI2 = ["SPY", "VGK", "EWJ", "IEF", "BWX", "USO", "GLD"]
CAPS = {"SPY": .30, "VGK": .30, "EWJ": .30, "IEF": 1.0, "BWX": .60, "USO": .25, "GLD": .25}
panel2 = cb.load_panel(UNI2, start="2006-01-01", end="2026-12-17")
me2 = month_ends(panel2[UNI2]); mret2 = me2.pct_change(); dret2 = panel2[UNI2].pct_change()

def gs_monthly_weights():
    rows = {}; prev = None
    for d in me2.index:
        if len(mret2.loc[:d].dropna()) < 10: continue
        ws = []
        for lb in (3, 6, 9):
            dr = dret2.loc[:d].tail(lb * 21).dropna()
            mu = np.array([me2[t].loc[:d].iloc[-1] / me2[t].loc[:d].iloc[-1 - lb] - 1 for t in UNI2])
            Sig = np.cov(dr.values.T) * 252
            bounds = [(0, CAPS[t]) for t in UNI2] + [(0, 1)]
            cons = [{"type": "eq", "fun": lambda w: w.sum() - 1},
                    {"type": "ineq", "fun": lambda w: 0.045**2 - w[:7] @ Sig @ w[:7]}]
            best = None
            starts = [np.array([0]*7 + [1.0]), np.ones(8)/8]
            if prev is not None: starts.append(prev)
            for x0 in starts:
                r = minimize(lambda w: -(mu @ w[:7]), x0, bounds=bounds, constraints=cons, method="SLSQP")
                if r.success and (best is None or r.fun < best.fun - 1e-9): best = r
            ws.append(best.x)
        w = np.mean(ws, axis=0); prev = w
        rows[d] = w
    W = pd.DataFrame(rows, index=UNI2 + ["CASH"]).T; W.columns = UNI2 + ["CASH"]
    return W

Wm = gs_monthly_weights()
print("r504 monthly weights", Wm.shape, Wm.index[0].date(), Wm.mean().round(3).to_dict())
# daily vol cap: decision weights each day = monthly base scaled by min(1, 5%/63d vol of base)
panel2c = panel2.copy(); panel2c["CASH"] = 1.0
base_daily_ret = (dret2.fillna(0).values @ Wm[UNI2].reindex(panel2.index, method="ffill").fillna(0).values.T)
# simpler: compute base return series with monthly weights applied next day
Wdaily = Wm.reindex(panel2.index, method="ffill").dropna()
base_r = pd.Series((dret2.loc[Wdaily.index].fillna(0).values * Wdaily[UNI2].shift(1).fillna(0).values).sum(axis=1),
                   index=Wdaily.index)
vol63 = base_r.rolling(63).std() * np.sqrt(252)
scale = (0.05 / vol63).clip(upper=1).fillna(1)
Wcap = Wdaily.copy()
for t in UNI2: Wcap[t] = Wdaily[t] * scale
Wcap["CASH"] = 1 - Wcap[UNI2].sum(axis=1)
# only keep decision rows where weights change materially or month-end (legs counting sanity)
chg = Wcap.diff().abs().max(axis=1) > 0.01
Wdec = Wcap[chg | Wcap.index.isin(Wm.index)]
print("r504 decision rows", len(Wdec), "capped days share", float((scale < 1).mean()))
finish("r504", panel2c, Wdec, {"id": "r504", "universe": UNI2})
