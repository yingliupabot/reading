"""r187：S&P 500 关联同业动量（Ali & Hirshleifer 2020 思路，同业 = 过去一年日收益相关最高的 20 只同成分股）十分位多空：
做多同业上月收益最高、做空最低；r187b：只做多同业收益最高 10%（PRE_REGISTER_r187.md §14）。
用法：python3 backtest_r187.py [r187|r187b]。同业定义与 2026-12-10/backtest_r184.py 一字不差。"""
import sys
import numpy as np, pandas as pd
import xs_engine as xe, common_run as cr

VAR = sys.argv[1] if len(sys.argv) > 1 else "r187"
NAME = {"r187": "r187-sp500-connected-peer-momentum", "r187b": "r187b-sp500-connected-peer-momentum-long"}[VAR]
LONG_ONLY = VAR == "r187b"
N_PEERS = 20

C, mem = xe.load_panel()
idx = C.index
Cv = C.values
Rv = C.pct_change(fill_method=None).values
col = {t: i for i, t in enumerate(C.columns)}
reb = cr.rebalance_positions(idx)
corr_own = []


def pick(d):
    F = d - 1
    m = xe.members_at(mem, idx[F], C.columns)
    ci = np.array([col[t] for t in m])
    win = Rv[F - 272:F + 1][:, ci]
    ok = ~np.isnan(win).any(axis=0)
    ci = ci[ok]; names = [t for t, o in zip(m, ok) if o]
    rc = Rv[F - 272:F - 20][:, ci]                 # F-272 … F-21，252 天
    cm = np.corrcoef(rc.T)
    np.fill_diagonal(cm, -np.inf)
    peers = np.argsort(-cm, axis=1)[:, :N_PEERS]
    R = Cv[F, ci] / Cv[F - 21, ci] - 1
    pr = R[peers].mean(axis=1)
    corr_own.append(float(np.corrcoef(pr, R)[0, 1]))
    k = int(0.1 * len(names))
    if k < 5:
        return None, None
    order = np.argsort(pr)
    return [names[i] for i in order[-k:]], [names[i] for i in order[:k]]


P = xe.run_portfolio(C, reb, pick, long_only=LONG_ONLY)
cr.finish(C, P, NAME, VAR, LONG_ONLY,
          "等权；退市/价格中断后收益记 0；同业 = 当月合格股票里 F−272…F−21 日收益相关最高的 20 只；"
          "信号 = 同业 21 日收益（F−21→F）等权平均；F = 调仓日前一天",
          extra={"avg_corr_peer_vs_own_1m_return": float(np.mean(corr_own))})
