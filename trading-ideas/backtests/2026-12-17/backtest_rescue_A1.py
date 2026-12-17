"""Rescue A1b: TFAA, rebalance only on mode/top6/defensive change. See PRE_REGISTER_rescue_A1.md."""
import numpy as np, pandas as pd
from scipy.optimize import minimize
from common_bt import load_panel, strat_daily, to_monthly, bear_mask_monthly, run_gate, add_bear, summarize, write_results

OFF = "SPY QQQ IWM EFA EEM VNQ GLD DBC IEF TLT".split()
panel = load_panel(OFF + ["TIP", "BIL"], start="2005-01-01", end="2026-12-17")
P = panel[panel["SPY"].notna()].sort_index()
spy_m = to_monthly(P["SPY"].pct_change())
me = P.groupby(P.index.to_period("M")).tail(1).index
mc = P.loc[me].copy(); mc.index = mc.index.to_period("M")
mret = mc.pct_change()
def mom(p, t):
    return np.mean([mc.loc[p, t] / mc.loc[p - k, t] - 1 for k in (1, 3, 6, 12)])
periods = [p for p in mc.index if pd.Period("2008-07", "M") <= p <= pd.Period("2026-10", "M")
           and mc.loc[p - 12, OFF + ["TIP", "BIL"]].notna().all()]
cols = OFF + ["BIL", "CASH"]
w = pd.DataFrame(0.0, index=pd.PeriodIndex(periods), columns=cols)
n_off = 0
prev_key = None; prev_row = None
for p in periods:
    if mom(p, "TIP") > 0:
        n_off += 1
        scores = {t: mom(p, t) for t in OFF}
        top = sorted(OFF, key=lambda t: (-scores[t], t))[:6]
        hist = mret.loc[p - 35:p, top].dropna()
        if len(hist) >= 36:
            cov = hist.cov().values
            cov = 0.5 * cov + 0.5 * np.diag(np.diag(cov))
            res = minimize(lambda x: x @ cov @ x, np.repeat(1/6, 6),
                           bounds=[(0, 0.25)] * 6,
                           constraints=[{"type": "eq", "fun": lambda x: x.sum() - 1}],
                           method="SLSQP")
            weights = res.x if res.success else np.repeat(1/6, 6)
        else:
            weights = np.repeat(1/6, 6)
        for t, wt in zip(top, weights): w.loc[p, t] = wt
    else:
        # defensive IEF vs BIL; BIL share -> cash (finish)
        if mom(p, "IEF") > mom(p, "BIL"): w.loc[p, "IEF"] = 1.0
    # rescue: keep previous target unless mode/top6/defensive key changes
    if mom(p, "TIP") > 0:
        scores = {t: mom(p, t) for t in OFF}
        key = ("off", tuple(sorted(sorted(OFF, key=lambda t: (-scores[t], t))[:6])))
    else:
        key = ("def", "IEF" if mom(p, "IEF") > mom(p, "BIL") else "BIL")
    if prev_key is not None and key == prev_key:
        w.loc[p] = prev_row
    else:
        prev_key = key; prev_row = w.loc[p].copy()
print("offense months", n_off, "of", len(periods))
# monthly run (same as batch1/2 helper)
longs = w.drop(columns=["CASH"]).clip(lower=0).sum(axis=1)
w["CASH"] = (1 - longs).clip(lower=0)
pos = {p: i for i, p in enumerate(mc.index)}
wd = w.copy(); wd.index = [me[pos[p]] for p in w.index]
res = {bps: strat_daily(P, wd, cost_bps=bps) for bps in (5, 10, 20)}
by = {bps: to_monthly(res[bps][0]) for bps in res}
idx = pd.PeriodIndex([p for p in by[5].index if pd.Period("2008-08", "M") <= p <= pd.Period("2026-11", "M")])
strat, spy = by[5].loc[idx], spy_m.loc[idx]
by = {bps: by[bps].loc[idx] for bps in by}
bear = bear_mask_monthly(P["SPY"], idx); turn, legs = res[5][1], res[5][2]; yrs = len(idx) / 12
out = run_gate(strat, spy, freq="M", turnover_per_year=turn / yrs, strat_by_cost=by, bear=bear)
out = add_bear(out, strat, spy, bear)
out.update(legs=int(legs), turnover_per_year=turn / yrs, cost_drag_bps_per_year=turn / yrs * 5,
           cash_convention="CASH=max(0,1-long_exposure); short rebate=0")
print("== A1b rescue", len(idx), idx[0], idx[-1], "legs", legs); summarize(out)
write_results("results_A1b.json", out, {"id": "A1b-tfaa-low-turnover-rescue",
    "rule": "TIP canary mom(1/3/6/12 avg)>0: Global10 top6 min-var 36m cov 50% diag shrink cap25%; else IEF/BIL higher mom (BIL=cash)"})
print("batch3 done")
