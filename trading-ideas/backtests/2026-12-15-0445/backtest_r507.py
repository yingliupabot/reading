"""2026-12-15（claude，0445 PT）第二批：r507 成交量趋势（Haugen & Baker 1996，OSAP VolumeTrend 定义），S&P 500 时点成分十分位多空；
预注册救援 r507b（五分位）。规则见 PRE_REGISTER_r507.md。用法：python3 backtest_r507.py r507 [r507b]。"""
import sys
import numpy as np, pandas as pd
import lib, xs_engine as xe, common_run as cr

NAMES = {"r507": "r507-sp500-volume-trend", "r507b": "r507b-sp500-volume-trend-quintile"}
C, mem = xe.load_panel()
idx = C.index
Cv = C.values
col = {t: i for i, t in enumerate(C.columns)}

p = pd.read_parquet(lib.PRICES, columns=["date", "ticker", "volume"])
p = p[(p.date >= "2000-01-01") & (p.date <= idx[-1])]
Vd = p.pivot(index="date", columns="ticker", values="volume").reindex(columns=C.columns)
Vd = Vd.where(Vd > 0)
VM = Vd.groupby(Vd.index.to_period("M")).sum(min_count=1)     # 月成交量（股数），全缺为 NaN
VM = VM.where(VM > 0)
VMv = VM.values
mon = VM.index
Q = 10


def signal_for(period):
    """period：调仓日所在月；用之前 60 个完整月。"""
    j = mon.get_loc(period)
    W = VMv[j - 60:j]
    k = np.arange(60, dtype=float)[:, None] * np.ones((1, W.shape[1]))
    ok = np.isfinite(W)
    n = ok.sum(axis=0)
    kk = np.where(ok, k, np.nan); ww = np.where(ok, W, np.nan)
    km = np.nanmean(kk, axis=0); wm = np.nanmean(ww, axis=0)
    b = np.nansum((kk - km) * (ww - wm), axis=0) / np.nansum((kk - km) ** 2, axis=0)
    s = b / wm
    s[n < 30] = np.nan
    return s


def pick(d):
    F = d - 1
    m = xe.members_at(mem, idx[F], C.columns)
    ci = np.array([col[t] for t in m])
    has_px = np.isfinite(Cv[F, ci]) & np.isfinite(Cv[d, ci])
    s = signal_for(idx[d].to_period("M"))[ci]
    ok = has_px & np.isfinite(s)
    sr = pd.Series(s[ok], index=[t for t, o in zip(m, ok) if o]).rank(method="first")
    n = len(sr); k = int(n / Q)
    longs = list(sr[sr <= k].index); shorts = list(sr[sr > n - k].index)
    return longs, shorts


if __name__ == "__main__":
    for v in sys.argv[1:] or ["r507"]:
        Q = 5 if v.endswith("b") else 10
        pos = cr.rebalance_positions(idx)
        P = xe.run_portfolio(C, pos, pick, long_only=False)
        out = cr.finish(C, P, NAMES[v], v, False,
                        "成交量趋势 = 之前 60 个完整月月成交量对时间趋势的 OLS 斜率 / 窗口均值（≥30 个有效月）；最低 1/%d 多、最高 1/%d 空，等权月调" % (Q, Q))
        f, h = out["full"], out["holdout"]
        print(v, out["tier"], "t", round(f["t_gate"], 2), "alpha", round(f["alpha_annual"] * 100, 2), "beta", round(f["beta"], 2),
              "| hold", round(h["alpha_annual"] * 100, 2), round(h["t_gate"], 2), "| entries", out["stock_entries"], "| leg", round(out["avg_leg_size"], 1))
