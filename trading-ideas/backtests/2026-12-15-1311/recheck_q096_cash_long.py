"""独立复核：r493 (quant-100 096) 两种现金口径。不 import gate.py / common_bt / backtest_batch*。
自己读价格、自己建权重、自己逐日算收益、手写 OLS 与 Newey-West。
口径 net  = 闲置现金 max(0, 1 - 净敞口)   （旧，做空回款也计息）
口径 long = 闲置现金 max(0, 1 - 多头敞口) （新，做空回款 rebate = 0）
口径 gross= 闲置现金 max(0, 1 - 总敞口)   （来源作者 quant-100 的口径，仅对照）
数据：../2026-12-15/_work/panel24.csv（Yahoo adjclose）、ff5_daily.csv、ff5_monthly.csv（Ken French）。
"""
import json, os
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(os.path.dirname(HERE), "2026-12-15", "_work")
MA9 = "SPY EFA EEM TLT IEF LQD GLD DBC VNQ".split()

px = pd.read_csv(os.path.join(WORK, "panel24.csv"), index_col=0, parse_dates=True)
px = px[px["SPY"].notna()].sort_index()[MA9]
dr = px.pct_change()

def read_ff(fname, ndig):
    out = {}
    for line in open(os.path.join(WORK, fname), encoding="latin-1"):
        p = [x.strip() for x in line.split(",")]
        if len(p) == 7 and p[0].isdigit() and len(p[0]) == ndig:
            out[p[0]] = float(p[6]) / 100.0
    return out

rfd_raw = read_ff("ff5_daily.csv", 8)
rfd = pd.Series({pd.Timestamp(k): v for k, v in rfd_raw.items()}).sort_index().reindex(px.index, method="ffill").fillna(0.0)
rfm_raw = read_ff("ff5_monthly.csv", 6)
rfm = pd.Series({pd.Period(k, freq="M"): v for k, v in rfm_raw.items()}).sort_index()

# ---- 信号与权重（月末收盘定，下月持有）----
ret252 = px / px.shift(252) - 1
bill252 = (1 + rfd).rolling(252).apply(np.prod, raw=True) - 1
vol60 = dr.rolling(60).std() * np.sqrt(252)
rank = ret252.rank(axis=1)
raw_w = pd.DataFrame(0.0, index=px.index, columns=MA9)
for t in MA9:
    a = np.sign(ret252[t] - bill252)
    b = 2 * (rank[t] - 1) / (len(MA9) - 1) - 1
    raw_w[t] = (0.5 * a + 0.5 * b) * (0.10 / vol60[t]) / len(MA9)
raw_w = raw_w.fillna(0.0)
gross = raw_w.abs().sum(axis=1)
raw_w = raw_w.mul(np.where(gross > 1, 1 / gross, 1.0), axis=0)
month_end = px.index.to_series().groupby(px.index.to_period("M")).max().values
W = raw_w.loc[pd.DatetimeIndex(month_end)]
W = W[W.index >= "2005-12-01"]
W = W.loc[(W.abs().sum(axis=1) > 1e-9).idxmax():]
W = W[W.index < px.index[-1]]

def simulate(cash_mode, cost_bps=5.0, borrow=0.005):
    daily = pd.Series(np.nan, index=px.index)
    prev = pd.Series(0.0, index=MA9)
    dates = list(W.index)
    for i, d in enumerate(dates):
        w = W.loc[d]
        lo = px.index.searchsorted(d, side="right")
        hi = px.index.searchsorted(dates[i + 1], side="right") if i + 1 < len(dates) else len(px.index)
        days = px.index[lo:hi]
        if len(days) == 0:
            prev = w; continue
        long_exp = w.clip(lower=0).sum(); short_exp = (-w.clip(upper=0)).sum()
        cash = {"net": max(0.0, 1 - w.sum()), "long": max(0.0, 1 - long_exp),
                "gross": max(0.0, 1 - long_exp - short_exp)}[cash_mode]
        r = dr.loc[days, MA9].fillna(0.0).values @ w.values
        r = r + cash * rfd.loc[days].values - short_exp * borrow / 252.0
        r[0] -= (w - prev).abs().sum() * cost_bps / 1e4
        daily.loc[days] = r
        prev = w
    daily = daily.dropna()
    m = (1 + daily).groupby(daily.index.to_period("M")).prod() - 1
    return m

def ols_nw(y, x):
    X = np.column_stack([np.ones(len(y)), x]); b = np.linalg.solve(X.T @ X, X.T @ y)
    e = y - X @ b; XtXi = np.linalg.inv(X.T @ X)
    t_ols = b[0] / np.sqrt(e @ e / (len(y) - 2) * XtXi[0, 0])
    lag = int(np.floor(4 * (len(y) / 100) ** (2 / 9)))
    S = (X * e[:, None]).T @ (X * e[:, None])
    for l in range(1, lag + 1):
        G = (X[l:] * e[l:, None]).T @ (X[:-l] * e[:-l, None])
        S += (1 - l / (lag + 1)) * (G + G.T)
    t_nw = b[0] / np.sqrt((XtXi @ S @ XtXi)[0, 0])
    return b, float(t_ols), float(t_nw)

spy_m = (1 + dr["SPY"]).groupby(px.index.to_period("M")).prod() - 1
out = {}
for mode in ("net", "long", "gross"):
    for bps in (5, 10, 20):
        s = simulate(mode, cost_bps=bps)
        spy = spy_m.reindex(s.index)
        rf = rfm.reindex(s.index).ffill()
        y = (s - rf).values; x = (spy - rf).values
        b, t1, t2 = ols_nw(y, x)
        k = int(len(y) * 0.7)
        bh, h1, h2 = ols_nw(y[k:], x[k:])
        nav = np.cumprod(1 + s.values)
        out["%s_%dbps" % (mode, bps)] = {
            "n": len(y), "alpha_ann": float(b[0] * 12), "beta": float(b[1]), "t_ols": t1, "t_nw": t2,
            "t_gate": min(t1, t2), "split_month": str(s.index[k]),
            "holdout_alpha_ann": float(bh[0] * 12), "holdout_t": min(h1, h2),
            "holdout_sharpe_rf0": float(s.values[k:].mean() / s.values[k:].std(ddof=1) * np.sqrt(12)),
            "sharpe_rf0": float(s.values.mean() / s.values.std(ddof=1) * np.sqrt(12)),
            "cum": float(nav[-1] - 1), "ann": float(nav[-1] ** (12 / len(y)) - 1),
            "maxdd": float((nav / np.maximum.accumulate(nav) - 1).min())}
main = {}
for mode in ("net", "long"):
    p = os.path.join(HERE, "results_q096_cash_%s.json" % mode)
    if os.path.exists(p):
        m = json.load(open(p))
        main[mode] = {"alpha_ann": m["full"]["alpha_annual"], "t_ols": m["full"]["t_ols"], "t_nw": m["full"]["t_nw"],
                      "holdout_alpha_ann": m["holdout"]["alpha_annual"], "holdout_t": m["holdout"]["t_gate"],
                      "t_gate_10bps": m["cost_sensitivity"]["10"]["t_gate"], "tier": m["tier"],
                      "cum": m["cumulative"]["strategy_total"], "maxdd": m["max_drawdown"]["strategy"]}
out["main_flow"] = main
out["avg_exposure"] = {"gross": float(W.abs().sum(axis=1).mean()), "net": float(W.sum(axis=1).mean()),
                       "long": float(W.clip(lower=0).sum(axis=1).mean())}
with open(os.path.join(HERE, "recheck_q096_cash_long.json"), "w") as f:
    json.dump(out, f, indent=1); f.write("\n")
print(json.dumps(out, indent=1))
