"""Batch2: r285 GLD/GDX Johansen pairs, r288 GARCH vol-target. See PRE_REGISTER_batch2.md.
Run with PYTHONPATH=$HOME/.local/lib/python3.12/site-packages (statsmodels)."""
import json, os
import numpy as np, pandas as pd
from common_bt import *

END = "2026-11-30"

def run_daily(eid, panel, weights, meta):
    spy_d = panel["SPY"].pct_change()
    outs, legs, turn = {}, None, None
    for bps in (5, 10, 20):
        s, turn, legs = strat_daily(panel, weights, cost_bps=bps)
        s = s.loc[:END]; outs[bps] = s
    strat = outs[5]; spy = spy_d.reindex(strat.index)
    assert spy.notna().all()
    bear = bear_mask_daily(panel["SPY"], strat.index)
    yrs = len(strat) / 252
    out = run_gate(strat, spy, freq="D", self_financing=False,
                   turnover_per_year=turn / yrs,
                   strat_by_cost={10: outs[10], 20: outs[20]},
                   has_short=bool((weights < -1e-9).any().any()), bear=bear)
    meta.update({"n_days": len(strat), "trades_legs": int(legs),
                 "turnover_total": float(turn)})
    print(eid, out["tier"], "t=%.2f" % out["full"]["t_gate"],
          "ho_t=%.2f legs=%d" % (out["holdout"]["t_gate"], legs))
    write_results("results_%s.json" % eid.split("-")[0], out, meta)
    return out

def r285():
    from statsmodels.tsa.vector_ar.vecm import coint_johansen
    panel = load_panel(["GLD", "GDX", "SPY"])
    px = panel[["GLD", "GDX"]].dropna()
    logp = np.log(px.values); dates = px.index
    weights = pd.DataFrame(0.0, index=dates, columns=["GLD", "GDX", "CASH"])
    state = 0; entries = 0
    for t in range(252, len(dates)):
        if dates[t] > pd.Timestamp(END): break
        r = coint_johansen(logp[t-252:t], 0, 1)
        ev = r.evec[:, 0]; h = -ev[1] / ev[0]
        spread20 = logp[t-20:t, 0] - h * logp[t-20:t, 1]
        z = (spread20[-1] - spread20.mean()) / spread20.std(ddof=1)
        if state == 0 and z < -1: state = 1; entries += 1
        elif state == 0 and z > 1: state = -1; entries += 1
        elif state == 1 and z >= 0: state = 0
        elif state == -1 and z <= 0: state = 0
        w1 = state / (1 + abs(h)); w2 = -state * h / (1 + abs(h))
        weights.iloc[t] = [w1, w2, 1 - w1 - w2]
    weights = weights.iloc[252:]
    weights = weights[weights.index <= END]
    # decision at close t applied t+1 by strat_daily; drop last decision day
    panel2 = panel.reindex(weights.index.union(panel.index[panel.index > weights.index[-1]]))
    return run_daily("r285-gld-gdx-johansen-pairs", panel, weights,
                     {"id": "r285-gld-gdx-johansen-pairs", "entries": entries})

def garch_forecast(r):
    from scipy.optimize import minimize
    r = np.asarray(r); v0 = np.var(r)
    def nll(p):
        om, a, b = p
        if om <= 0 or a < 0 or b < 0 or a + b >= 0.999: return 1e10
        var = np.empty_like(r); var[0] = v0
        for i in range(1, len(r)):
            var[i] = om + a * r[i-1]**2 + b * var[i-1]
        return 0.5 * np.sum(np.log(var) + r**2 / var)
    res = minimize(nll, [v0*0.05, 0.08, 0.90], method="Nelder-Mead",
                   options={"maxiter": 400, "xatol": 1e-7, "fatol": 1e-7})
    om, a, b = res.x
    var = v0
    for i in range(1, len(r)):
        var = om + a * r[i-1]**2 + b * var
    var_next = om + a * r[-1]**2 + b * var
    return float(np.sqrt(252 * var_next)), [float(x) for x in res.x]

def r288():
    panel = load_panel(["SPY"])
    spy = panel["SPY"].loc["2005-01-01":END]
    logr = np.log(spy).diff().dropna()
    month_ends = spy.resample("M").last().index
    month_ends = [d for d in month_ends if pd.Timestamp("2005-12-01") <= d <= pd.Timestamp(END)]
    # map to actual trading day <= month end
    rows, cur, trades = {}, 0.0, 0
    for d in month_ends:
        td = spy.index[spy.index <= d][-1]
        hist = logr.loc[:td]
        vol, params = garch_forecast(hist.values)
        target = min(1.5, 0.15 / vol)
        if abs(target - cur) > 0.10:
            cur = target; trades += 1
        rows[td] = cur
    weights = pd.DataFrame({"SPY": list(rows.values())}, index=list(rows.keys()))
    weights["CASH"] = 1 - weights["SPY"]
    print("r288 rebalances", trades, "weight range", weights.SPY.min(), weights.SPY.max())
    return run_daily("r288-garch-vol-target-spy", panel, weights,
                     {"id": "r288-garch-vol-target-spy", "rebalances": trades})

if __name__ == "__main__":
    r285(); r288()
