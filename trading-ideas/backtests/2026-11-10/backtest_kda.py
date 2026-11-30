"""r14-kda: Kipnis Defensive Adaptive Asset Allocation (KDA, 2019).
Pre-registered in PRE_REGISTER.md. Monthly, month-end close decisions, hold next month.
Score = 12*r21 + 4*r63 + 2*r126 + r252 (rN = p0/pN - 1, N trading days).
Canary EEM/AGG: both >0 -> 100% investment; one -> 50/50; none -> 100% crash protection.
Selection: top 5 by score, score > 0. Allocation: min-variance, long-only,
Sigma_ij = sd21_i * sd21_j * rho_w_ij, rho_w = (12*rho21+4*rho63+2*rho126+rho252)/19.
Crash protection: IEF if score_IEF > 0 else BIL. Weights <2% dropped, renormalized.
Cost: monthly turnover (buys+sells) x 5bps, charged first trading day of holding month.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns
from scipy.optimize import minimize

INV = ["SPY", "VGK", "EWJ", "EEM", "VNQ", "RWX", "IEF", "TLT", "DBC", "GLD"]
ALL = INV + ["AGG", "BIL"]

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

px = {t: load(t) for t in ALL}
spy_px = px["SPY"]
# common calendar: SPY trading days; align every series to it (positional indexing
# in score_at/minvar_weights assumes identical indexes; BIL starts 2007-05-30)
cal = spy_px.index
px = {t: s.reindex(cal) for t, s in px.items()}
dret = {t: px[t].pct_change() for t in ALL}

# month-end decision dates: ACTUAL last trading day of each month
_tmp = pd.Series(spy_px.index, index=spy_px.index)
me_idx = _tmp.groupby(_tmp.index.to_period("M")).max()
# first decision: need 252 trading days of history for every asset
def score_at(m, t):
    """momentum score for ticker t at month-end m (a Timestamp in cal)."""
    i = cal.get_loc(m)
    if i < 252:
        return None
    p0 = px[t].iloc[i]
    return float(12 * (p0 / px[t].iloc[i - 21] - 1) + 4 * (p0 / px[t].iloc[i - 63] - 1)
                 + 2 * (p0 / px[t].iloc[i - 126] - 1) + (p0 / px[t].iloc[i - 252] - 1))

def minvar_weights(assets, m):
    """Min-variance weights for `assets` at month-end m. Returns dict."""
    i = cal.get_loc(m)
    n = len(assets)
    if n == 0:
        return {}
    if n == 1:
        return {assets[0]: 1.0}
    sd = {}
    for a in assets:
        r = dret[a].iloc[i - 20:i + 1]
        sd[a] = float(r.std(ddof=1))
    rho_w = np.zeros((n, n))
    for N, wgt in [(21, 12), (63, 4), (126, 2), (252, 1)]:
        sub = pd.DataFrame({a: dret[a].iloc[i - N + 1:i + 1] for a in assets})
        rho_w += wgt * sub.corr().values
    rho_w /= 19.0
    sig = np.array([sd[a] for a in assets])
    cov = np.outer(sig, sig) * rho_w + np.eye(n) * 1e-10
    x0 = np.ones(n) / n
    res = minimize(lambda w: float(w @ cov @ w), x0,
                   bounds=[(0.0, 1.0)] * n,
                   constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1.0}],
                   method="SLSQP", options={"maxiter": 500})
    w = res.x if res.success else x0
    w = np.clip(w, 0, None)
    # drop <2% and renormalize (AllocateSmartly implementation note)
    w = np.where(w < 0.02, 0.0, w)
    if w.sum() <= 0:
        w = x0
    else:
        w = w / w.sum()
    return {a: float(wi) for a, wi in zip(assets, w) if wi > 0}

decisions = [m for m in me_idx if m >= pd.Timestamp("2008-01-31") and m <= pd.Timestamp("2026-09-30")]
print("decisions:", len(decisions), decisions[0].date(), "->", decisions[-1].date())

holdings = {}
prev_w = {}
trades = 0
canary_full = canary_half = canary_zero = 0
for m in decisions:
    scores = {t: score_at(m, t) for t in ALL}
    n_pos = int(scores["EEM"] > 0) + int(scores["AGG"] > 0)
    inv_frac = {2: 1.0, 1: 0.5, 0: 0.0}[n_pos]
    if n_pos == 2:
        canary_full += 1
    elif n_pos == 1:
        canary_half += 1
    else:
        canary_zero += 1
    ranked = sorted(INV, key=lambda a: scores[a], reverse=True)
    sel = [a for a in ranked[:5] if scores[a] > 0]
    w_inv = minvar_weights(sel, m) if sel else {}
    # crash protection
    crash = "IEF" if scores["IEF"] > 0 else "BIL"
    w = {}
    for a, wi in w_inv.items():
        w[a] = w.get(a, 0.0) + inv_frac * wi
    if inv_frac < 1.0:
        w[crash] = w.get(crash, 0.0) + (1.0 - inv_frac)
    keys = set(prev_w) | set(w)
    buys = sum(max(w.get(k, 0.0) - prev_w.get(k, 0.0), 0.0) for k in keys)
    sells = sum(max(prev_w.get(k, 0.0) - w.get(k, 0.0), 0.0) for k in keys)
    cost = (buys + sells) * 0.0005
    trades += sum(1 for k in keys if abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) > 1e-9)
    holdings[m] = (w, cost)
    prev_w = w

print("trades (slot changes):", trades, "| canary full/half/zero:",
      canary_full, canary_half, canary_zero)

strat_daily = pd.Series(index=spy_px.index, dtype=float)
cost_day = {}
for m, (w, cost) in holdings.items():
    nxt = m + pd.offsets.MonthBegin(1)
    nxt_end = m + pd.offsets.MonthEnd(1)
    days = spy_px.loc[nxt:nxt_end].index
    if len(days) == 0:
        continue
    cost_day[days[0]] = cost
    for d in days:
        strat_daily.loc[d] = sum(wi * dret[f].loc[d] for f, wi in w.items())
strat_daily = strat_daily.loc["2008-02-01":"2026-10-31"].dropna()
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())

strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy_px.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
print("months:", len(strat_m))

out = report("r14-kda", strat_daily, strat_m, 12, spy_px, spy_m, trades,
             "2008-02->2026-10")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_kda.json", "w"), indent=2, ensure_ascii=False)
