"""r16-ocrp: Orthogonal Cluster Risk Parity (Varadi 2026, default ERC version).
Pre-registered in PRE_REGISTER.md. Monthly: at each month-end, use the past 252
trading days of daily arithmetic returns for the 12 ETFs.
Stage 0 dedup: (1) |corr|>=0.995 pairs -> drop the member less positively
correlated with the rest of the universe (tie: higher vol); (2) NNLS of each
survivor on the other survivors and on their negatives, R^2>=0.995 -> drop;
(3) |corr|>=0.98 pairs -> same rule as (1). Stage 1 OMP: standardize survivors
to unit vol, equal-weight average = universe index; greedy OMP until explained
variance >=95%, then backward-elimination (drop a factor if 95% still reached).
Stage 2 grouping: each survivor to the factor with highest correlation.
Stage 3 ERC: within-group ERC, then between-group ERC on group composites.
ERC solved via Spinu's convex formulation (min 0.5 w'Sw - (1/n) sum log w),
SLSQP, normalized to sum 1 — same ERC solution as Varadi's CCD solver.
Month-end signal, next trading day close execution.
"""
import pandas as pd, numpy as np, json, sys
from scipy.optimize import nnls, minimize
sys.path.insert(0, ".")
from lib import report, monthly_returns

FUNDS = ["SPY", "EFA", "EEM", "EWJ", "IEF", "TLT", "LQD", "HYG", "TIP", "DBC", "GLD", "IYR"]

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

px = {t: load(t) for t in FUNDS}
spy_px = px["SPY"]
rets = {t: s.pct_change(fill_method=None) for t, s in px.items()}
R = pd.DataFrame({t: rets[t] for t in FUNDS}).reindex(spy_px.index)

def dedup(Rw):
    """Stage 0. Rw: DataFrame of daily arithmetic returns (252 x k). Returns list of kept tickers."""
    kept = list(Rw.columns)
    # helper: drop one of a highly-correlated pair
    def drop_pair(kept, thresh):
        while True:
            sub = Rw[kept]
            C = sub.corr().to_numpy()
            np.fill_diagonal(C, 0.0)
            amax = np.abs(C).max()
            if amax < thresh:
                return kept
            i, j = np.unravel_index(np.abs(C).argmax(), C.shape)
            a, b = kept[i], kept[j]
            # mean correlation of each with the rest of the universe
            ma = np.mean([C[i, k] for k in range(len(kept)) if k != i and k != j])
            mb = np.mean([C[j, k] for k in range(len(kept)) if k != i and k != j])
            va = Rw[a].std(); vb = Rw[b].std()
            # keep the one more positively correlated with the rest; tie -> lower vol
            if (ma, -va) >= (mb, -vb):
                drop = b
            else:
                drop = a
            kept = [k for k in kept if k != drop]
            if len(kept) <= 1:
                return kept
    kept = drop_pair(kept, 0.995)
    # NNLS step
    changed = True
    while changed and len(kept) > 1:
        changed = False
        for t in list(kept):
            others = [k for k in kept if k != t]
            X = Rw[others].to_numpy()
            y = Rw[t].to_numpy()
            ok = ~np.isnan(X).any(axis=1) & ~np.isnan(y)
            Xo, yo = X[ok], y[ok]
            if len(yo) < 50:
                continue
            for yy in (yo, -yo):
                coef, _ = nnls(Xo, yy)
                pred = Xo @ coef
                ss_res = ((yy - pred) ** 2).sum()
                ss_tot = ((yy - yy.mean()) ** 2).sum()
                r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 0.0
                if r2 >= 0.995:
                    kept = [k for k in kept if k != t]
                    changed = True
                    break
            if changed:
                break
    kept = drop_pair(kept, 0.98)
    return kept

def omp_factors(Rw):
    """Stage 1. Returns list of factor tickers."""
    X = Rw.to_numpy(dtype=float)
    X = (X - np.nanmean(X, axis=0)) / np.nanstd(X, axis=0)
    idx = np.nanmean(X, axis=1)
    idx = idx - idx.mean()
    selected = []
    resid = idx.copy()
    var_tot = (idx ** 2).sum()
    def r2_of(sel):
        if not sel:
            return 0.0
        A = X[:, sel]
        coef, *_ = np.linalg.lstsq(A, idx, rcond=None)
        r = idx - A @ coef
        return 1 - (r ** 2).sum() / var_tot
    while r2_of(selected) < 0.95 and len(selected) < X.shape[1]:
        corrs = []
        for k in range(X.shape[1]):
            if k in selected:
                corrs.append(-1.0)
                continue
            cc = np.corrcoef(X[:, k], resid)[0, 1]
            corrs.append(abs(cc) if not np.isnan(cc) else -1.0)
        k = int(np.argmax(corrs))
        selected.append(k)
        A = X[:, selected]
        coef, *_ = np.linalg.lstsq(A, idx, rcond=None)
        resid = idx - A @ coef
    # backward elimination
    improved = True
    while improved and len(selected) > 1:
        improved = False
        for k in list(selected):
            rest = [s for s in selected if s != k]
            if r2_of(rest) >= 0.95:
                selected = rest
                improved = True
                break
    return [Rw.columns[s] for s in selected]

def erc_weights(cov):
    """Equal risk contribution via Spinu convex formulation.
    NOTE: the sum-to-1 constraint must NOT be imposed inside the optimization:
    the FOC w_i*(Sw)_i = c holds only unconstrained; with an equality constraint
    the solution is tilted (w_i*(Sw)_i = c - lambda*w_i). Solve unconstrained,
    then normalize — normalization preserves risk-contribution ratios."""
    n_ = cov.shape[0]
    if n_ == 1:
        return np.array([1.0])
    cov = cov + np.eye(n_) * 1e-10
    def obj(w):
        return 0.5 * w @ cov @ w - (1.0 / n_) * np.sum(np.log(np.maximum(w, 1e-12)))
    def grad(w):
        return cov @ w - (1.0 / n_) / np.maximum(w, 1e-12)
    res = minimize(obj, np.ones(n_) / n_, jac=grad, bounds=[(1e-8, None)] * n_,
                   method="L-BFGS-B", options={"maxiter": 500, "ftol": 1e-14})
    w = np.maximum(res.x, 0.0)
    return w / w.sum()

def next_td(idx, d):
    """First trading day strictly after date d (clamped to last available day)."""
    i = idx.searchsorted(d, side="right")
    return idx[min(i, len(idx) - 1)]

def ocrp_weights(Rw):
    """Full pipeline for one month-end window. Returns dict ticker -> weight."""
    Rw = Rw.dropna(axis=0, how="any")   # drop days where any fund lacks a return
    kept = dedup(Rw)
    if len(kept) == 0:
        return {}
    sub = Rw[kept]
    factors = omp_factors(sub)
    # Stage 2: group each survivor to its highest-correlation factor
    C = sub.corr()
    groups = {f: [] for f in factors}
    for t in kept:
        f = max(factors, key=lambda ff: C.loc[t, ff])
        groups[f].append(t)
    # Stage 3: within-group ERC
    w_within = {}
    group_rets = {}
    for f, members in groups.items():
        if len(members) == 1:
            w_within[members[0]] = 1.0
            group_rets[f] = sub[members[0]]
        else:
            cov = sub[members].cov().to_numpy()
            w = erc_weights(cov)
            for m_, wi in zip(members, w):
                w_within[m_] = float(wi)
            group_rets[f] = sum(wi * sub[m_] for m_, wi in zip(members, w))
    if len(groups) == 1:
        w_group = {list(groups)[0]: 1.0}
    else:
        G = pd.DataFrame(group_rets)
        cov = G.cov().to_numpy()
        wg = erc_weights(cov)
        w_group = {f: float(wi) for f, wi in zip(G.columns, wg)}
    out = {}
    for f, members in groups.items():
        for m_ in members:
            out[m_] = w_group[f] * w_within[m_]
    return out

me = {t: s.resample("M").last() for t, s in px.items()}
months = me["SPY"].index
decisions = [m for m in months if m >= pd.Timestamp("2008-04-30") and m <= pd.Timestamp("2026-10-31")]
print("decisions:", len(decisions), decisions[0].date(), "->", decisions[-1].date())

dret = {t: s.pct_change(fill_method=None).reindex(spy_px.index).fillna(0.0) for t, s in px.items()}

holdings = {}
prev_w = {}
trades = 0
for m in decisions:
    end = spy_px.index.searchsorted(m, side="right") - 1  # last trading day <= month-end
    start = max(0, end - 251)
    Rw = R.iloc[start:end + 1].copy()
    Rw = Rw.dropna(axis=1, how="all")
    w = ocrp_weights(Rw)
    keys = set(prev_w) | set(w)
    trades += sum(1 for k in keys if abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) > 1e-9)
    holdings[m] = w
    prev_w = w
print("trades:", trades)
print("sample weights (last):", {k: round(v, 3) for k, v in holdings[decisions[-1]].items()})

strat_daily = pd.Series(index=spy_px.index, dtype=float)
cost_day = {}
prev_w = {}
dec_sorted = sorted(holdings)
for i, m in enumerate(dec_sorted):
    w = holdings[m]
    keys = set(prev_w) | set(w)
    buys = sum(max(w.get(k, 0.0) - prev_w.get(k, 0.0), 0.0) for k in keys)
    sells = sum(max(prev_w.get(k, 0.0) - w.get(k, 0.0), 0.0) for k in keys)
    idx = spy_px.index.get_indexer([m], method="bfill")[0]
    exec_day = next_td(spy_px.index, m)
    cost_day[exec_day] = (buys + sells) * 0.0005
    nxt_m = dec_sorted[i + 1] if i + 1 < len(dec_sorted) else pd.Timestamp("2026-11-30")
    nxt_exec = next_td(spy_px.index, nxt_m)
    days = spy_px.index[(spy_px.index > exec_day) & (spy_px.index <= nxt_exec)]
    for d in days:
        strat_daily.loc[d] = sum(wi * dret[f].loc[d] for f, wi in w.items())
    prev_w = w
strat_daily = strat_daily.dropna()
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c

strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy_px.pct_change(fill_method=None).loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
print("months:", len(strat_m))

out = report("r16-ocrp", strat_daily, strat_m, 12, spy_px, spy_m, trades, "2008-05->2026-11")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_ocrp.json", "w"), indent=2, ensure_ascii=False)
