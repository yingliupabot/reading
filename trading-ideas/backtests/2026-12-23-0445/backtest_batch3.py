"""2026-12-23（claude，0445 PT）第三批：r880 负协方差 beta 分量 β⁻（Doshi & Jacobs 2026）十分位多空，当月窗口；
r880b 63 日窗口。规则见 PRE_REGISTER_batch3.md。用法：python3 backtest_batch3.py r880 r880b"""
import os, sys
import numpy as np, pandas as pd
import lib, xs_engine as xe, run_common as rc

NAMES = {"r880": "r880-sp500-negative-beta-component", "r880b": "r880b-sp500-negative-beta-component-63d"}


def dec(s, lo_good=True):
    s = s.dropna().sort_index().sort_values(kind="mergesort")
    n = max(1, int(len(s) / 10))
    lo, hi = list(s.index[:n]), list(s.index[-n:])
    return (lo, hi) if lo_good else (hi, lo)


def run(VAR, C, mem):
    idx = C.index
    R = C.pct_change(fill_method=None).values
    cols = np.array(C.columns); colidx = {t: i for i, t in enumerate(cols)}
    reb = rc.rebalance_positions(idx, "M")
    me_all = xe.period_end_positions(idx, "M")
    cache = {}

    def sig(d):
        if d in cache:
            return cache[d]
        names = xe.members_at(mem, idx[d], C.columns)
        ci = np.array([colidx[t] for t in names])
        if VAR == "r880":
            lo = me_all[me_all < d][-1] + 1
            r = R[lo:d + 1][:, ci]
            keep = np.isfinite(r).all(0)
        else:
            r = R[d - 62:d + 1][:, ci]
            keep = np.isnan(r).sum(0) <= 5
        keep &= np.isfinite(C.values[d, ci])
        r = np.nan_to_num(r[:, keep], nan=0.0)
        nm = cols[ci][keep]
        N = r.shape[1]
        S = np.cov(r, rowvar=False)
        w = np.full(N, 1.0 / N)
        sm = w @ S @ w
        T = S * w[None, :]
        np.fill_diagonal(T, 0.0)
        bneg = np.minimum(T, 0).sum(1) / sm
        bpos = (np.maximum(T, 0).sum(1) + np.diag(S) * w) / sm
        out = {k: pd.Series(v, index=nm) for k, v in (("neg", bneg), ("pos", bpos), ("beta", bneg + bpos))}
        cache[d] = out
        return out

    P = xe.run_portfolio(C, reb, lambda d: dec(sig(d)["neg"], lo_good=False), long_only=False)
    diag = {}
    spy_d = C["SPY"].pct_change(fill_method=None).fillna(0.0)
    for k in ("pos", "beta"):
        Pk = xe.run_portfolio(C, reb, lambda d, k=k: dec(sig(d)[k], lo_good=False), long_only=False)
        gk = lib.evaluate(Pk["gross"], spy_d, C[["SPY"]], rc.START, rc.END, "M", NAMES[VAR] + "_diag_" + k,
                          n_eff=450, cost_bps=0, self_financing=True)
        os.remove(os.path.join(lib.HERE, "returns_%s_diag_%s.csv" % (NAMES[VAR], k)))
        diag["high_minus_low_" + k] = {"gross_t": gk["full"]["t_gate"], "gross_alpha_annual": gk["full"]["alpha_annual"]}
    print("diag:", diag)
    win = "当月日收益（≥15 日、收益齐全）" if VAR == "r880" else "过去 63 个交易日（缺日 ≤5）"
    desc = "用%s的两两协方差算 β⁻（与等权市场各成分负协方差之和/市场方差），β⁻ 最高 1/10 多、最低 1/10 空，等权，月调" % win
    return rc.finish(C, P, NAMES[VAR], VAR, False, desc, extra={"diagnostics_gross": diag})


if __name__ == "__main__":
    import warnings; warnings.filterwarnings("ignore")
    C, mem = xe.load_panel()
    for v in (sys.argv[1:] or ["r880"]):
        rc.summary(v, run(v, C, mem))
