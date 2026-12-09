"""Independent recheck of r118 — does NOT import gate.py or common_backtest.
Recomputes alpha t (OLS + Newey-West HAC, statsmodels) and segment Sharpes
from the saved daily return arrays. Pass bar: |t_recheck - t_gate| < 0.05 and
all segment Sharpes within 0.01. Also checks the gross (0bps) variant."""
import json, math, os
import numpy as np
import pandas as pd
import statsmodels.api as sm

_HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.join(_HERE, "_work")
R = _HERE

rf_map = {}
for line in open(f"{W}/ff_rf_daily.csv", encoding="latin-1"):
    parts = [p.strip() for p in line.split(",")]
    if len(parts) >= 5 and len(parts[0]) == 8 and parts[0].isdigit():
        try:
            rf_map[pd.Timestamp(parts[0]).date()] = float(parts[4]) / 100.0
        except ValueError:
            pass
last_rf = rf_map[max(rf_map)]

def nw_lag(T):
    return int(math.floor(4 * (T / 100.0) ** (2.0 / 9.0)))

def sharpe(r):
    r = np.asarray(r, float)
    return float(r.mean() / r.std(ddof=1) * math.sqrt(252))

def check(tag, resfile):
    strat = np.load(f"{W}/strat_r118{tag}.npy")
    spy = np.load(f"{W}/spy_r118{tag}.npy")
    dates = [pd.Timestamp(d).date() for d in json.load(open(f"{W}/dates_r118{tag}.json"))]
    res = json.load(open(f"{R}/{resfile}"))
    n = len(strat)
    split = int(0.8 * n)
    rf = np.array([rf_map.get(d, last_rf) for d in dates])
    y, x = strat - rf, spy - rf
    for label, sl in (("full", slice(None)), ("holdout", slice(split, None))):
        X = sm.add_constant(x[sl])
        m = sm.OLS(y[sl], X).fit()
        lag = nw_lag(sl.stop - sl.start if sl.start is not None else n) if label == "full" else nw_lag(n - split)
        m2 = sm.OLS(y[sl], X).fit(cov_type="HAC", cov_kwds={"maxlags": lag, "use_correction": True})
        t_r = min(float(m.tvalues[0]), float(m2.tvalues[0]))
        print("%s %s: t_recheck %.3f vs gate %.3f (ols %.2f nw %.2f)" % (
            tag or "5bps", label, t_r, res[label]["t_gate"], res[label]["t_ols"], res[label]["t_nw"]))
        assert abs(t_r - res[label]["t_gate"]) < 0.05, "%s %s t mismatch" % (tag, label)
    q = pd.read_csv(f"{W}/panel_qqq_spy_2006.csv", index_col=0, parse_dates=True)
    sp = q["SPY"].reindex(pd.DatetimeIndex(dates))
    peak = sp.cummax()
    bear = (sp / peak - 1.0 <= -0.20).values
    segs = {"screen": slice(0, split), "holdout": slice(split, None), "full": slice(None),
            "bear": bear, "non_bear": ~bear}
    for k, s in segs.items():
        a, b = sharpe(strat[s]), sharpe(spy[s])
        g = res["segments"][k]
        assert abs(a - g["sharpe"]) < 0.01 and abs(b - g["spy_sharpe"]) < 0.01, k
    print("%s segments: all Sharpes match (screen %.3f holdout %.3f full %.3f bear %.3f)" % (
        tag or "5bps", sharpe(strat[:split]), sharpe(strat[split:]), sharpe(strat), sharpe(strat[bear])))
    assert abs((np.prod(1 + strat) - 1) - res["cumulative"]["strategy_total"]) < 1e-9
    print("%s cumulative matches: %.2f%%" % (tag or "5bps", (np.prod(1 + strat) - 1) * 100))

check("", "results_r118.json")
check("_gross", "results_r118_gross.json")
print("RECHECK r118: PASS (5bps + gross)")
