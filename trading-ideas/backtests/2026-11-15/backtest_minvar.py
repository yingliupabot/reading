"""r19-minvar: Clarke et al. (2011) long-only minimum-variance portfolio,
11 GICS sector ETFs. Pre-registered in PRE_REGISTER.md.
Monthly: 36m rolling sample covariance of monthly returns, SLSQP min w'Sw,
w>=0, sum w=1, ridge 1e-6 if singular. XLC excluded until it has 36m history.
Execution: month-end signal, next trading day close; earn from day after.
Cost 5bps on turnover. Window 2009-01 -> 2026-10.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns, sharpe, cumret, maxdd
from scipy.optimize import minimize

SECTORS = ["XLB","XLE","XLF","XLI","XLK","XLP","XLU","XLV","XLY","XLC","VNQ"]

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

spy_px = load("SPY")
cal = spy_px.index
px = {t: load(t).reindex(cal) for t in SECTORS}
dret = {t: px[t].pct_change() for t in SECTORS}
# monthly returns (month-end compounded)
mret = {t: (1 + dret[t]).resample("M").prod() - 1 for t in SECTORS}
mret_df = pd.DataFrame(mret)
mret_df.index = mret_df.index.to_period("M")

_tmp = pd.Series(cal, index=cal)
me_idx = _tmp.groupby(_tmp.index.to_period("M")).max()  # month-end trading days
months = sorted(me_idx.index.to_timestamp("M").to_period("M"))

def next_td(d):
    i = cal.searchsorted(d, side="right")
    return cal[min(i, len(cal) - 1)]

def minvar_w(cov):
    n = cov.shape[0]
    if n == 1:
        return np.array([1.0])
    cov = cov + np.eye(n) * 1e-6
    x0 = np.ones(n) / n
    res = minimize(lambda w: float(w @ cov @ w), x0,
                   bounds=[(0.0, 1.0)] * n,
                   constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1.0}],
                   method="SLSQP", options={"maxiter": 500})
    w = res.x if res.success else x0
    w = np.clip(w, 0, None)
    return w / w.sum() if w.sum() > 0 else x0

# decisions: month-ends Dec 2008 .. Sep 2026 (hold Oct 2026 last full month;
# extend through Oct 2026 decision -> hold Nov 2026 partial, data ends 2026-11-13)
decisions = [m for m in me_idx if m >= pd.Timestamp("2008-12-31") and m <= pd.Timestamp("2026-10-30")]
print("decisions:", len(decisions), decisions[0].date(), "->", decisions[-1].date())

strat_daily = pd.Series(index=cal, dtype=float)
cost_day, legs = {}, 0
prev_w, weights_hist, maxw_hist = {}, [], []
for i, m in enumerate(decisions):
    # assets with full 36 monthly returns ending at m
    p = m.to_period("M")
    sub_all = mret_df.loc[:p]
    avail = [t for t in SECTORS if sub_all[t].dropna().shape[0] >= 36 and not pd.isna(sub_all[t].iloc[-1])]
    # need the last 36 months ending at m
    sub = sub_all[avail].tail(36)
    avail = [t for t in avail if sub[t].notna().sum() == 36]
    sub = sub_all[avail].tail(36)
    cov = sub.cov().values
    w = minvar_w(cov)
    wdict = {t: float(wi) for t, wi in zip(avail, w) if wi > 1e-9}
    weights_hist.append((m, wdict))
    maxw_hist.append(max(wdict.values()))
    exec_day = next_td(m)
    for k in set(prev_w) | set(wdict):
        if abs(prev_w.get(k, 0.0)) < 1e-12 and abs(wdict.get(k, 0.0)) > 1e-12:
            legs += 1
    turnover = sum(abs(wdict.get(k, 0.0) - prev_w.get(k, 0.0)) for k in set(prev_w) | set(wdict))
    cost_day[exec_day] = turnover * 0.0005
    nxt = next_td(decisions[i + 1]) if i + 1 < len(decisions) else cal[-1]
    days = cal[(cal > exec_day) & (cal <= nxt)]
    if len(days) == 0:
        prev_w = wdict
        continue
    r = pd.DataFrame({t: dret[t].loc[days] for t in wdict})
    strat_daily.loc[days] = (r * pd.Series(wdict)).sum(axis=1, skipna=True)
    prev_w = wdict
strat_daily = strat_daily.dropna()
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
print("legs:", legs, "mean max weight:", round(float(np.mean(maxw_hist)), 3),
      "max max weight:", round(float(np.max(maxw_hist)), 3))

spy_daily = spy_px.pct_change()
strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy_daily.loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
out = report("r19-minvar", strat_daily, strat_m.loc[common], 12, spy_px, spy_m.loc[common], legs, "2009-01->2026-10")
out["max_weight_mean"] = round(float(np.mean(maxw_hist)), 3)
out["max_weight_max"] = round(float(np.max(maxw_hist)), 3)
out["n_decisions"] = len(decisions)
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_minvar.json", "w"), indent=2, ensure_ascii=False)
