"""r186：S&P 500 显著性理论 ST（Cosemans & Frehen 2021，基线 θ=0.1、δ=0.7、上月日收益）十分位多空：做多 ST 最低、做空最高；
r186b：只做多 ST 最低 10%（PRE_REGISTER_r186.md §14）。用法：python3 backtest_r186.py [r186|r186b]"""
import sys
import numpy as np, pandas as pd
import xs_engine as xe, common_run as cr

VAR = sys.argv[1] if len(sys.argv) > 1 else "r186"
NAME = {"r186": "r186-sp500-salience-theory", "r186b": "r186b-sp500-salience-theory-long"}[VAR]
LONG_ONLY = VAR == "r186b"
THETA, DELTA, WIN = 0.1, 0.7, 21

C, mem = xe.load_panel()
idx = C.index
Rv = C.pct_change(fill_method=None).values
col = {t: i for i, t in enumerate(C.columns)}
reb = cr.rebalance_positions(idx)
st_stats = []


def st_measure(r, rbar):
    """r: S×N 日收益（可含 NaN）；rbar: S 参照收益。返回每列 ST。"""
    out = np.full(r.shape[1], np.nan)
    sal = np.abs(r - rbar[:, None]) / (np.abs(r) + np.abs(rbar)[:, None] + THETA)
    for j in range(r.shape[1]):
        ok = ~np.isnan(r[:, j])
        S = ok.sum()
        if S < 15:
            continue
        x = r[ok, j]; s = sal[ok, j]
        k = pd.Series(-s).rank(method="average").values      # 1 = 最显著
        w = DELTA ** k
        w = w / w.mean()                                     # E[ω]=1
        out[j] = float(np.mean(w * x) - np.mean(x))          # = cov(ω, r)
    return out


def pick(d):
    F = d - 1
    m = xe.members_at(mem, idx[F], C.columns)
    ci = np.array([col[t] for t in m])
    r = Rv[F - WIN + 1:F + 1][:, ci]
    rbar = np.nanmean(r, axis=1)
    st = st_measure(r, rbar)
    ok = ~np.isnan(st)
    names = [t for t, o in zip(m, ok) if o]; st = st[ok]
    k = int(0.1 * len(names))
    if k < 5:
        return None, None
    order = np.argsort(st)
    st_stats.append((float(st[order[:k]].mean()), float(st[order[-k:]].mean()), len(names)))
    return [names[i] for i in order[:k]], [names[i] for i in order[-k:]]


P = xe.run_portfolio(C, reb, pick, long_only=LONG_ONLY)
a = np.array(st_stats)
cr.finish(C, P, NAME, VAR, LONG_ONLY,
          "等权；退市/价格中断后收益记 0；ST 用 F−20…F 共 21 个日收益（F = 调仓日前一天），参照收益 = 当日合格成分股等权平均；"
          "θ=0.1、δ=0.7，名次并列取平均，ω 归一到均值 1，ST = mean(ω·r) − mean(r)",
          extra={"st_mean_low_decile": float(a[:, 0].mean()), "st_mean_high_decile": float(a[:, 1].mean()),
                 "avg_universe": float(a[:, 2].mean())})
