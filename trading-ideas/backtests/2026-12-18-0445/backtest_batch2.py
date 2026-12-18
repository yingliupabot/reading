"""2026-12-18（claude，0445 PT）第二批：r679 名义股价（Birru & Wang 2016）+ r679b 只做多；
r680 Corwin-Schultz 高低价价差（2012）+ r680b 63 日。规则见 PRE_REGISTER_batch2.md。
用法：python3 backtest_batch2.py r679 r679b r680 r680b"""
import sys
import numpy as np, pandas as pd
import lib, xs_engine as xe, common_run as cr
from backtest_batch1 import Ctx, quint

NAMES = {"r679": "r679-sp500-nominal-price", "r679b": "r679b-sp500-nominal-price-long",
         "r680": "r680-sp500-corwin-schultz-spread", "r680b": "r680b-sp500-corwin-schultz-spread-63d"}
K = 3 - 2 * np.sqrt(2)


def cs_spread(H, L, Cl):
    """逐对相邻两日的 Corwin-Schultz 价差，返回与 H 同形状（第 t 行 = 第 t−1、t 两日）。"""
    with np.errstate(all="ignore"):
        lhl = np.log(H / L) ** 2
        beta = lhl[1:] + lhl[:-1]
        gamma = np.log(np.maximum(H[1:], H[:-1]) / np.minimum(L[1:], L[:-1])) ** 2
        alpha = (np.sqrt(2 * beta) - np.sqrt(beta)) / K - np.sqrt(gamma / K)
        S = 2 * (np.exp(alpha) - 1) / (1 + np.exp(alpha))
        S = np.maximum(S, 0.0)
        ratio = Cl[1:] / Cl[:-1]
        S[(ratio > 1.5) | (ratio < 0.67) | ~np.isfinite(ratio)] = np.nan
    out = np.full(H.shape, np.nan); out[1:] = S
    return out


def run(VAR, X, reb):
    hl = X.hl
    if VAR.startswith("r679"):
        Cl = hl["close"].values

        def pick(d):
            if X.jmap[d] < 13:
                return None, None
            names, ci = X.names(d)
            p = Cl[d, ci]
            ok = np.isfinite(p) & (p > 0)
            return quint(pd.Series(p[ok], index=X.cols[ci][ok]), lo_good=False)
        lo = VAR == "r679b"
        desc = "月末未复权收盘价最高 1/5 " + ("等权做多（满仓）" if lo else "多、最低 1/5 空，等权")
    else:
        S = cs_spread(hl["high"].values, hl["low"].values, hl["close"].values)
        W, MINV = (21, 15) if VAR == "r680" else (63, 45)

        def pick(d):
            if X.jmap[d] < 13:
                return None, None
            names, ci = X.names(d)
            v = S[d - W + 1:d + 1][:, ci]
            m = np.nanmean(v, 0) if True else None
            ok = np.isfinite(v).sum(0) >= MINV
            return quint(pd.Series(m[ok], index=X.cols[ci][ok]), lo_good=False)
        lo = False
        desc = "过去 %d 个交易日 Corwin-Schultz 高低价价差均值最高 1/5 多、最低 1/5 空，等权" % W
    P = xe.run_portfolio(X.C, reb, pick, long_only=lo)
    return cr.finish(X.C, P, NAMES[VAR], VAR, lo, desc)


if __name__ == "__main__":
    import warnings; warnings.filterwarnings("ignore")
    C, mem = xe.load_panel()
    reb = cr.rebalance_positions(C.index)
    X = Ctx(C, mem)
    for v in (sys.argv[1:] or ["r679"]):
        o = run(v, X, reb)
        f = o["full"]; h = o["holdout"]
        print(v, "t", round(f["t_gate"], 2), "alpha", round(f["alpha_annual"], 4), "beta", round(f["beta"], 2),
              "HO alpha", round(h["alpha_annual"], 4), "HO t", round(h["t_gate"], 2), "tier", o["tier"], flush=True)


def run_low(X, reb):
    """r679c：月末未复权价最低 1/5 只做多（PRE_REGISTER_rescue.md 第二段）；diag：全成分等权。"""
    Cl = X.hl["close"].values

    def pick(d):
        if X.jmap[d] < 13:
            return None, None
        names, ci = X.names(d)
        p = Cl[d, ci]; ok = np.isfinite(p) & (p > 0)
        lo_, hi_ = quint(pd.Series(p[ok], index=X.cols[ci][ok]), lo_good=True)
        return lo_, hi_

    def pick_all(d):
        if X.jmap[d] < 13:
            return None, None
        names, ci = X.names(d)
        p = Cl[d, ci]; ok = np.isfinite(p) & (p > 0) & np.isfinite(X.Cv[d, ci])
        return list(X.cols[ci][ok]), []
    out = {}
    P = xe.run_portfolio(X.C, reb, pick, long_only=True)
    out["r679c"] = cr.finish(X.C, P, "r679c-sp500-low-nominal-price-long", "r679c", True,
                             "月末未复权收盘价最低 1/5 等权做多（满仓）；看了 r679/r679b 结果后的反号版，事后选择")
    P2 = xe.run_portfolio(X.C, reb, pick_all, long_only=True)
    out["diag"] = cr.finish(X.C, P2, "diag-sp500-equal-weight-all", "diag", True, "全部当期成分等权（诊断，不算试验）")
    return out
