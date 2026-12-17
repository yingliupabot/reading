"""2026-12-17（claude，0445 PT）第五批：r645 协峰度（Dittmar 2002）；r646 Kelly-Jiang 尾部 beta（2014）。
规则见 PRE_REGISTER_batch5.md。用法：python3 backtest_batch5.py r645 r646"""
import os, sys
import numpy as np, pandas as pd
import lib, xs_engine as xe, common_run as cr

NAMES = {"r645": "r645-sp500-cokurtosis", "r646": "r646-sp500-kelly-jiang-tail-beta"}


def monthly_excess(C):
    idx = C.index
    me_pos = np.where(np.asarray(lib.month_end_mask(idx)))[0]
    rf_d, _ = lib.rf_daily_series(idx)
    rfm = (1 + rf_d).groupby(idx.to_period("M")).prod()
    Pm = C.iloc[me_pos]
    Rm = Pm.pct_change(fill_method=None)
    per = idx[me_pos].to_period("M")
    Rm = Rm.sub(rfm.reindex(per).values, axis=0)
    Rm.index = per
    return Rm, me_pos


def tail_lambda(mem):
    p = pd.read_parquet(lib.PRICES, columns=["date", "ticker", "adj_close"])
    p = p[(p.date >= "1989-12-01") & (p.date <= "2026-12-10")]
    CL = p.pivot(index="date", columns="ticker", values="adj_close").sort_index()
    R = CL.pct_change(fill_method=None)
    per = R.index.to_period("M")
    lam = {}
    for m in per.unique():
        if m < pd.Period("1990-01", "M"):
            continue
        rows = R[per == m]
        names = xe.members_at(mem, rows.index[-1], CL.columns)
        v = rows[names].values.ravel(); v = v[np.isfinite(v)]
        u = np.quantile(v, 0.05)
        tail = v[v < u]
        lam[m] = float(np.mean(np.log(tail / u)))
    return pd.Series(lam)


def run(VAR, C, mem, reb, lam=None):
    idx = C.index
    Rm, me_pos = monthly_excess(C)
    jmap = {p: j for j, p in enumerate(me_pos)}
    spy = Rm["SPY"].values
    cols = np.array(C.columns); colidx = {t: i for i, t in enumerate(cols)}
    RV = Rm.values

    def pick(d):
        j = jmap[d]
        names = xe.members_at(mem, idx[d], C.columns)
        ci = np.array([colidx[t] for t in names])
        if VAR == "r645":
            W = 60
            Y = RV[j - W + 1:j + 1][:, ci]; x = spy[j - W + 1:j + 1]
            ok = np.isfinite(Y).sum(0) >= 54
            xc = x - x.mean()
            X = np.column_stack([np.ones(W), x, xc ** 2, xc ** 3])
        else:
            W = min(120, j - 1)
            pers = Rm.index[j - W + 1:j + 1]
            lprev = lam.reindex(pers - 1).values
            Y = RV[j - W + 1:j + 1][:, ci]
            ok = np.isfinite(Y).sum(0) >= 36
            X = np.column_stack([np.ones(W), lprev])
        Y = Y[:, ok]; nm = cols[ci][ok]
        cs = []
        for k in range(Y.shape[1]):
            m = np.isfinite(Y[:, k]) & np.isfinite(X).all(1)
            cs.append(np.linalg.lstsq(X[m], Y[m, k], rcond=None)[0][-1])
        s = pd.Series(cs, index=nm).sort_values(kind="mergesort")
        n = max(1, int(len(s) / 5))
        return list(s.index[-n:]), list(s.index[:n])

    P = xe.run_portfolio(C, reb, pick, long_only=False)
    desc = ("过去 60 个月月超额收益对 SPY 超额、离均值平方、离均值立方回归，立方项系数（协峰度）最高 1/5 多、最低 1/5 空，等权"
            if VAR == "r645" else
            "成分股当月日收益合并取 5%% 分位做 Hill 尾部指数 λ；过去 120 个月（至少 36）月超额收益对 λ(t−1) 回归斜率最高 1/5 多、最低 1/5 空，等权")
    extra = {"lambda_last": float(lam.iloc[-1]), "lambda_mean": float(lam.mean())} if lam is not None else None
    return cr.finish(C, P, NAMES[VAR], VAR, False, desc.replace("%%", "%"), extra=extra)


if __name__ == "__main__":
    C, mem = xe.load_panel()
    reb = cr.rebalance_positions(C.index)
    lam = None
    for v in (sys.argv[1:] or ["r645"]):
        if v == "r646" and lam is None:
            lam = tail_lambda(mem)
            print("lambda", lam.index[0], lam.index[-1], round(lam.mean(), 4), len(lam))
        o = run(v, C, mem, reb, lam)
        f = o["full"]; h = o["holdout"]
        print(v, "t", round(f["t_gate"], 2), "alpha", round(f["alpha_annual"], 4), "beta", round(f["beta"], 2),
              "HO alpha", round(h["alpha_annual"], 4), "HO t", round(h["t_gate"], 2), "tier", o["tier"],
              "cost10", round(o["cost_sensitivity"]["10bps"]["t_gate"], 2))
