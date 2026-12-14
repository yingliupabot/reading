"""2026-12-14（claude，0445 PT）第一批：r438 杠杆效应上行相关（Doshi, Jacobs & Sert 2026，日高低价代理）、
r439 52 周低点邻近度（Chen & Yu）、r440 动量 + 52 周低点各半组合；预注册救援 r438b（63 日窗口）、r439b（两端十分位）。
规则见 PRE_REGISTER_r438.md / r439.md / r440.md。用法：python3 backtest_r438_r440.py r438 [r439 ...]。"""
import sys
import numpy as np, pandas as pd
import lib, xs_engine as xe, common_run as cr

NAMES = {"r438": "r438-sp500-leverage-effect-upside-corr", "r438b": "r438b-sp500-leverage-effect-upside-corr-63d",
         "r439": "r439-sp500-52-week-low-nearness", "r439b": "r439b-sp500-52-week-low-decile-extremes",
         "r440": "r440-sp500-momentum-plus-52-week-low"}
C, mem = xe.load_panel()
idx = C.index
Cv = C.values
col = {t: i for i, t in enumerate(C.columns)}
VAR = None
_HL = {}


def hl():
    if not _HL:
        p = pd.read_parquet(lib.PRICES, columns=["date", "ticker", "high", "low"])
        p = p[(p.date >= xe.LOAD_FROM) & (p.date <= idx[-1])]
        for c in ("high", "low"):
            _HL[c] = p.pivot(index="date", columns="ticker", values=c).reindex(index=idx, columns=C.columns).values
        with np.errstate(divide="ignore", invalid="ignore"):
            ratio = _HL["high"] / _HL["low"]
            V = np.where((ratio > 0) & np.isfinite(ratio), np.log(ratio) ** 2 / (4 * np.log(2)), np.nan)
        _HL["V"] = V
        _HL["pos"] = np.where(np.isfinite(ratio), ratio > 1.0, False)
    return _HL


def universe(F, look):
    m = xe.members_at(mem, idx[F], C.columns)
    ci = np.array([col[t] for t in m])
    px = Cv[F - look:F + 1][:, ci]
    ok = ~np.isnan(px).any(axis=0)
    return ci[ok], [t for t, o in zip(m, ok) if o]


def sort_pick(score, names, q, low_long=True, rest_short=False):
    s = pd.Series(score, index=names).dropna()
    r = s.rank(method="first")
    n = len(s)
    k = int(n / q)
    lo = list(r[r <= k].index); hi = list(r[r > n - k].index)
    if rest_short:
        rest = list(r[r > k].index)
        return (lo, rest) if low_long else (hi, list(r[r <= n - k].index))
    return (lo, hi) if low_long else (hi, lo)


def pick_lev(d, win):
    F = d - 1
    H = hl()
    ci, names = universe(F, win + 1)
    r = Cv[F - win + 1:F + 1, ci] / Cv[F - win:F, ci] - 1
    V = H["V"][F - win:F + 1][:, ci]
    dV = np.diff(V, axis=0)
    pos = H["pos"][F - win + 1:F + 1][:, ci]
    good = np.isfinite(r).all(axis=0) & np.isfinite(dV).all(axis=0) & (pos.sum(axis=0) >= int(np.ceil(win * 18 / 21)))
    dVp = np.maximum(dV, 0)
    with np.errstate(divide="ignore", invalid="ignore"):
        rho = (r * dVp).sum(axis=0) / (np.sqrt((r ** 2).sum(axis=0)) * np.sqrt((dV ** 2).sum(axis=0)))
    rho = np.where(good & np.isfinite(rho), rho, np.nan)
    return sort_pick(rho, names, 5, low_long=True)


def low_score(F):
    ci, names = universe(F, 252)
    px = Cv[F - 251:F + 1][:, ci]
    return px[-1] / px.min(axis=0), names


def pick_low(d, extremes=False):
    F = d - 1
    s, names = low_score(F)
    return sort_pick(s, names, 10, low_long=True, rest_short=not extremes)


def pick_mom(d):
    F = d - 1
    ci, names = universe(F, 252)
    mom = Cv[F - 21, ci] / Cv[F - 252, ci] - 1
    return sort_pick(mom, names, 10, low_long=False)


if __name__ == "__main__":
    for v in sys.argv[1:] or ["r438"]:
        VAR = v
        pos = cr.rebalance_positions(idx)
        if v in ("r438", "r438b"):
            win = 21 if v == "r438" else 63
            P = xe.run_portfolio(C, pos, lambda d: pick_lev(d, win), long_only=False)
            note = "ρΔV+ 用 %d 日窗口、Parkinson 日方差代理，最低五分位多、最高五分位空，等权" % win
        elif v in ("r439", "r439b"):
            P = xe.run_portfolio(C, pos, lambda d: pick_low(d, v == "r439b"), long_only=False)
            note = "LOW=收盘/252 日最低收盘，最低 10%% 多、%s空，等权" % ("最高 10% " if v == "r439b" else "其余 90% ")
        else:
            A = xe.run_portfolio(C, pos, lambda d: pick_low(d, False), long_only=False)
            B = xe.run_portfolio(C, pos, pick_mom, long_only=False)
            P = {k: 0.5 * A[k] + 0.5 * B[k] for k in ("gross", "turn", "short_on")}
            P["entries"] = A["entries"] + B["entries"]; P["sizes"] = [(a + b) / 2 for a, b in zip(A["sizes"], B["sizes"])]
            note = "52 周低点腿（同 r439）与 12-1 动量十分位多空各 50%，日收益按 0.5/0.5 合成（近似每日再平衡）"
        out = cr.finish(C, P, NAMES[v], v, False, note)
        f, h = out["full"], out["holdout"]
        print(v, out["tier"], "t", round(f["t_gate"], 2), "alpha", round(f["alpha_annual"] * 100, 2), "beta", round(f["beta"], 2),
              "| hold", round(h["alpha_annual"] * 100, 2), round(h["t_gate"], 2), "| entries", out["stock_entries"])
