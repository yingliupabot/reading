"""r77 probe step 2: anchored-regime HMM (Gaussian approximation) + all-weather.

PROBE ONLY. Differences vs paper (Allain & Kogelbauer, arXiv:2611.41189):
  * Gaussian emissions instead of Student-t (nu=6, common-shape scale).
    Gaussian EM is more sensitive to 2008 outliers; regime means can be
    pulled by extremes. Numbers here do NOT represent the paper version.
  * OACI-EM approximated: anchor clamping of responsibilities in the E-step
    (hard = one-hot, soft = floor 0.90) + projection of the 5 explicit mean
    constraints in the M-step (see CONSTRAINTS). No posterior-regularisation
    Lagrangian, no template-weighted likelihood (weights 100/400) -- the
    full constrained M-step is out of probe scope.
  * Forward-backward implemented manually (numpy) so anchors can be clamped;
    hmmlearn is NOT used for fitting (only installed as a cross-check lib).
  * Standardisation: trailing 60m EWMA (span 60, min 36 obs), z clip +-4,
    moments through t-1 -- paper-faithful. Consequence: first z 2009-01,
    first expanding refit with >=40 z-months 2012-04, strategy 2012-05..2015-12
    (44 months, NO 2008 crisis in the strategy window -- headline limitation).
  * LUACOAS proxy = IEF ret - LQD ret (FRED dead); LUATTRUU = TLT;
    NEIXCTAT = own Eq.(A.2)-style trend proxy; see fetch_panel.py.

Regime order: 0 Crisis, 1 Inflation, 2 Expansion, 3 Fragile.
Anchors (active only once training end >= anchor + 12m):
  hard Crisis: 2008-10, 2008-11
  soft (>=0.90): Crisis 2008-09; Inflation 1974-09, 2022-03/06/09 (out of
    window); Expansion 1997-06, 2005-06, 2016-06 (out); Fragile 2011-08,
    2015-08, 2018-12 (out).
Template tilt beta=0.4; EMA w=0.35, S=8 (alpha=2/9); cost 5bp per $ traded.
All-weather: w_eq=g~(Exp), w_bond=g~(Cri)+g~(Fra), w_comm=g~(Inf).
"""
import json
import time

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from sklearn.cluster import KMeans

PANEL = "panel_raw.csv"
COLS = ["SPXT", "LUATTRUU", "YC_10Y_3M", "LF98TRUU", "LUACOAS", "VIX",
        "BCOMTR", "BCIT1T", "DXY", "MXEF", "NEIXCTAT", "CU_AU_RATIO"]
EPS = 0.25
BETA = 0.4
W_EMA, S_EMA = 0.35, 8
ALPHA_EMA = 2 / (S_EMA + 1)
COST_BPS = 0.0005
K = 4
N_ITER, TOL = 200, 1e-4

# sign-template mean vectors (Table I.6; 0 = unconstrained). Order = COLS.
TEMPLATE = {
    0: np.array([-1, +1, 0, -1, +1, +1, -1, 0, 0, 0, 0, 0], dtype=float),  # Crisis
    1: np.array([0, 0, +1, 0, 0, 0, +1, +1, 0, 0, 0, 0], dtype=float),   # Inflation
    2: np.array([+1, 0, 0, +1, -1, -1, 0, 0, 0, 0, 0, 0], dtype=float),  # Expansion
    3: np.array([+1, 0, 0, 0, +1, +1, 0, 0, 0, 0, 0, 0], dtype=float),   # Fragile
}
# explicit mean constraints from HUNT §2.1 (col idx, lower, upper)
I = {c: i for i, c in enumerate(COLS)}
CONSTRAINTS = {
    0: [(I["SPXT"], -np.inf, -2 * EPS), (I["VIX"], EPS, np.inf)],
    1: [(I["BCOMTR"], 2.5 * EPS, np.inf), (I["BCIT1T"], 2.5 * EPS, np.inf)],
    3: [(I["SPXT"], 0.0, EPS)],
}
ANCHORS = [  # (period, regime, hard?)
    ("1997-06", 2, False), ("2005-06", 2, False),
    ("2008-09", 0, False), ("2008-10", 0, True), ("2008-11", 0, True),
    ("2011-08", 3, False), ("2015-08", 3, False),
]


def standardise(raw, min_obs=36):
    """Trailing 60m EWMA z-scores, moments through t-1, clip +-4."""
    z = pd.DataFrame(index=raw.index, columns=raw.columns, dtype=float)
    for c in raw.columns:
        s = raw[c]
        mu = s.ewm(span=60, min_periods=min_obs, adjust=True).mean().shift(1)
        sd = s.ewm(span=60, min_periods=min_obs, adjust=True).std(bias=False).shift(1)
        z[c] = ((s - mu) / sd.clip(lower=1e-8)).clip(-4, 4)
    return z


def log_gauss_diag(X, means, vars_):
    T, D = X.shape
    out = np.empty((T, K))
    for k in range(K):
        v = vars_[k]
        out[:, k] = -0.5 * (np.sum(np.log(2 * np.pi * v))
                            + np.sum((X - means[k]) ** 2 / v, axis=1))
    return out


def forward_backward(logp, pi, A):
    """Scaled forward-backward. Returns loglik, gamma, xi, alpha(last filtered)."""
    T = logp.shape[0]
    logA = np.log(np.clip(A, 1e-300, None))
    logpi = np.log(np.clip(pi, 1e-300, None))
    alpha = np.empty((T, K))
    scale = np.empty(T)
    la = logpi + logp[0]
    m = la.max()
    a = np.exp(la - m)
    scale[0] = a.sum()
    alpha[0] = a / scale[0]
    ll = m + np.log(scale[0])
    for t in range(1, T):
        la = logp[t] + np.logaddexp.reduce(
            np.log(np.clip(alpha[t - 1], 1e-300, None))[:, None] + logA, axis=0)
        m = la.max()
        a = np.exp(la - m)
        scale[t] = a.sum()
        alpha[t] = a / scale[t]
        ll += m + np.log(scale[t])
    beta = np.empty((T, K))
    beta[-1] = 1.0
    for t in range(T - 2, -1, -1):
        b = (A * (np.exp(logp[t + 1]) * beta[t + 1])[None, :]).sum(axis=1)
        beta[t] = b / max(b.sum(), 1e-300)
    gamma = alpha * beta
    gamma /= gamma.sum(axis=1, keepdims=True)
    xi = np.empty((T - 1, K, K))
    for t in range(T - 1):
        x = (alpha[t][:, None] * A
             * (np.exp(logp[t + 1]) * beta[t + 1])[None, :])
        xi[t] = x / max(x.sum(), 1e-300)
    return ll, gamma, xi, alpha[-1]


def project_means(means):
    means = means.copy()
    for k, cons in CONSTRAINTS.items():
        for j, lo, hi in cons:
            means[k, j] = np.clip(means[k, j], lo, hi)
    return means


def fit_hmm(X, dates, rng):
    """EM with anchor clamping + mean projection. Returns dict of params."""
    T, D = X.shape
    km = KMeans(n_clusters=K, n_init=10, random_state=0).fit(X)
    cents = km.cluster_centers_
    # Hungarian match: cluster -> regime maximising dot(centroid, template sign)
    score = np.array([[float(cents[c] @ TEMPLATE[k])
                       for k in range(K)] for c in range(K)])
    rows, cols_ = linear_sum_assignment(-score)
    remap = {int(c): int(k) for c, k in zip(rows, cols_)}
    means = np.zeros((K, D))
    for c, k in remap.items():
        means[k] = cents[c]
    means = project_means(means)
    vars_ = np.tile(np.var(X, axis=0) + 1e-6, (K, 1))
    pi = np.full(K, 1 / K)
    A = np.full((K, K), 0.1 / (K - 1))
    np.fill_diagonal(A, 0.7)
    A = A / A.sum(axis=1, keepdims=True)
    # active anchors inside this training window
    end = dates[-1]
    active = {}
    for dstr, k, hard in ANCHORS:
        d = pd.Period(dstr, freq="M")
        if d + 12 <= end and d in dates:
            active[dates.get_loc(d)] = (k, hard)
    prev_ll = -np.inf
    for it in range(N_ITER):
        logp = log_gauss_diag(X, means, vars_)
        ll, gamma, xi, _ = forward_backward(logp, pi, A)
        # anchor clamping (OACI approximation)
        for t, (k, hard) in active.items():
            if hard:
                gamma[t] = 0.0
                gamma[t, k] = 1.0
            elif gamma[t, k] < 0.90:
                rest = gamma[t].sum() - gamma[t, k]
                gamma[t] = gamma[t] * (0.10 / max(rest, 1e-12))
                gamma[t, k] = 0.90
        pi = gamma[0] / gamma[0].sum()
        A = xi.sum(axis=0)
        A = A / np.maximum(A.sum(axis=1, keepdims=True), 1e-12)
        Nk = gamma.sum(axis=0)
        means = (gamma.T @ X) / np.maximum(Nk, 1e-12)[:, None]
        means = project_means(means)
        for k in range(K):
            diff = X - means[k]
            vars_[k] = (gamma[:, k][:, None] * diff ** 2).sum(axis=0) / max(Nk[k], 1e-12)
        vars_ = np.clip(vars_, 1e-6, None)
        if abs(ll - prev_ll) < TOL:
            break
        prev_ll = ll
    return {"means": means, "vars": vars_, "pi": pi, "A": A, "loglik": prev_ll,
            "n_iter": it + 1, "n_anchor_active": len(active)}


def main():
    import os
    min_obs = int(os.environ.get("MIN_OBS", "36"))
    suffix = f"_min{min_obs}"
    t0 = time.time()
    raw = pd.read_csv(PANEL, index_col=0, parse_dates=False)
    raw.index = pd.PeriodIndex(raw.index, freq="M")
    raw = raw[COLS].astype(float)
    z = standardise(raw, min_obs=min_obs)
    z = z.dropna()  # first complete z row; NEIXCTAT NaN until 2007-02
    print(f"z-scores: {z.index[0]} -> {z.index[-1]}, n={len(z)}")
    # expanding refit: first fit needs >=40 z-months
    dates = z.index
    first = 40  # z[0..39] trains, signal at dates[40]... define below
    # signal month t: fit on z <= t, position for t+1. First t with 40 obs:
    # fit on z[0:40] -> t = dates[39], position month dates[40].
    sig_months = []
    g_raw = []  # tilted filtered probs at signal month t
    refit_secs = []
    for end_i in range(39, len(dates) - 1):  # leave one month for the position
        t = dates[end_i]
        X = z.iloc[: end_i + 1].values
        dts = z.index[: end_i + 1]
        ts = time.time()
        p = fit_hmm(X, dts, None)
        refit_secs.append(time.time() - ts)
        logp = log_gauss_diag(X[-1:], p["means"], p["vars"])
        # filtered prob at t: run forward filter over full training set
        _, _, _, filt = forward_backward(
            log_gauss_diag(X, p["means"], p["vars"]), p["pi"], p["A"])
        # template tilt
        x = X[-1]
        adj = np.empty(K)
        for k in range(K):
            sgn = TEMPLATE[k]
            nz = sgn != 0
            align = float(x[nz] @ sgn[nz]) / max(np.linalg.norm(sgn[nz]), 1e-12)
            adj[k] = filt[k] * np.exp(BETA * align)
        adj /= adj.sum()
        sig_months.append(t)
        g_raw.append(adj)
        if end_i in (39, 40) or end_i == len(dates) - 2:
            print(f"refit end {t}: iters={p['n_iter']} ll={p['loglik']:.1f} "
                  f"anchors={p['n_anchor_active']} filt={np.round(filt, 3)} "
                  f"tilted={np.round(adj, 3)} {time.time()-ts:.2f}s")
    g_raw = np.array(g_raw)
    sig_months = pd.PeriodIndex(sig_months, freq="M")
    # EMA smoothing (eq 8)
    e = g_raw[0].copy()
    g_tilde = np.empty_like(g_raw)
    for i, g in enumerate(g_raw):
        if i > 0:
            e = (1 - ALPHA_EMA) * e + ALPHA_EMA * g
        g_tilde[i] = W_EMA * g + (1 - W_EMA) * e
        g_tilde[i] /= g_tilde[i].sum()
    # positions for month t+1
    pos_months = sig_months + 1
    w_eq = g_tilde[:, 2]
    w_bd = g_tilde[:, 0] + g_tilde[:, 3]
    w_cm = g_tilde[:, 1]
    W = pd.DataFrame({"SPY": w_eq, "TLT": w_bd, "DBC": w_cm}, index=pos_months)
    # asset monthly total returns (from raw panel)
    R = raw[["SPXT", "LUATTRUU", "BCOMTR"]].rename(
        columns={"SPXT": "SPY", "LUATTRUU": "TLT", "BCOMTR": "DBC"})
    strat = pd.Series(index=pos_months, dtype=float)
    prev_w = np.zeros(3)
    for i, m in enumerate(pos_months):
        w = W.iloc[i].values
        r = R.loc[m].values
        turnover = 0.5 * np.abs(w - prev_w).sum()
        strat[m] = float(w @ r - COST_BPS * turnover)
        prev_w = w
    spy = R.loc[pos_months, "SPY"]
    ew = R.loc[pos_months].mean(axis=1)

    def sharpe(s):
        return float(s.mean() / s.std(ddof=1) * np.sqrt(12)) if len(s) > 1 else np.nan

    def maxdd(s):
        w = (1 + s).cumprod()
        return float((w / w.cummax() - 1).min())

    regime = pd.Series(np.argmax(g_tilde, axis=1), index=sig_months)
    names = ["Crisis", "Inflation", "Expansion", "Fragile"]
    dist = {names[k]: int((regime == k).sum()) for k in range(K)}
    res = {
        "probe_window": "2006-01..2015-12",
        "min_obs_ewma": min_obs,
        "z_first_month": str(z.index[0]),
        "anchors_usable_in_probe": "only 2011-08 Fragile (active 2012-08+); "
            "2008-09/10/11 Crisis anchors predate first z-score, 1997/2005 "
            "predate panel -- OACI anchoring nearly inoperative in this window",
        "strategy_months": [str(m) for m in pos_months],
        "n_strategy_months": len(strat),
        "strategy_sharpe": sharpe(strat),
        "strategy_mean_monthly_pct": float(strat.mean() * 100),
        "strategy_vol_monthly_pct": float(strat.std(ddof=1) * 100),
        "strategy_maxdd": maxdd(strat),
        "strategy_total_return_pct": float(((1 + strat).prod() - 1) * 100),
        "spy_sharpe_same_months": sharpe(spy),
        "spy_mean_monthly_pct": float(spy.mean() * 100),
        "spy_maxdd": maxdd(spy),
        "spy_total_return_pct": float(((1 + spy).prod() - 1) * 100),
        "equal_weight_3asset_sharpe": sharpe(ew),
        "equal_weight_3asset_maxdd": maxdd(ew),
        "regime_distribution_signal_months": dist,
        "mean_tilde_prob": {names[k]: float(g_tilde[:, k].mean()) for k in range(K)},
        "mean_max_tilde_prob": float(g_tilde.max(axis=1).mean()),
        "frac_months_max_prob_gt_0.9": float((g_tilde.max(axis=1) > 0.9).mean()),
        "mean_weights": {"SPY": float(W["SPY"].mean()), "TLT": float(W["TLT"].mean()),
                         "DBC": float(W["DBC"].mean())},
        "refit_seconds_mean": float(np.mean(refit_secs)),
        "refit_seconds_max": float(np.max(refit_secs)),
        "refit_seconds_total": float(np.sum(refit_secs)),
        "n_refits": len(refit_secs),
        "total_runtime_seconds": float(time.time() - t0),
        "note": "GAUSSIAN approximation to Student-t HMM; OACI approximated "
                "(anchor clamping + mean projection). NOT the paper version. "
                "Strategy window 2012-05..2015-12 has no SPY >=20% drawdown "
                "bear segment; no 80/20 split; NOT a compliance test.",
    }
    strat.to_csv(f"strategy_monthly_returns{suffix}.csv", header=["strategy_ret"])
    W.to_csv(f"weights{suffix}.csv")
    pd.DataFrame(g_tilde, index=sig_months,
                 columns=[f"gtilde_{n}" for n in names]).to_csv(f"gtilde{suffix}.csv")
    with open(f"probe_results{suffix}.json", "w") as f:
        json.dump(res, f, indent=2)
    print("\n=== PROBE RESULT ===")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
