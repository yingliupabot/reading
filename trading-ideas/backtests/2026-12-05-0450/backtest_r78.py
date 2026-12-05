"""2026-12-05（claude 第二轮）：r78 S&P 500 高成交量溢价（Gervais, Kaniel & Mingelgrin 2001）。规则见 PRE_REGISTER.md。
用法：python3 backtest_r78.py DATA [--longhedge | --hold50]   （两种预先定死的 r78b 抢救，按死因二选一）
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib, common
from lib import COST

LONGHEDGE = "--longhedge" in sys.argv; HOLD50 = "--hold50" in sys.argv
K = ("r78b-sp500-high-volume-long-hedged" if LONGHEDGE else
     "r78b-sp500-high-volume-premium-hold50" if HOLD50 else "r78-sp500-high-volume-premium")
START, END = "2006-12-04", "2026-12-03"
LOOK, TOPK, HOLD, MINN = 50, 5, (50 if HOLD50 else 20), 5

p = pd.read_parquet(os.path.join(D, "sp", "prices.parquet"), columns=["date", "ticker", "close", "volume", "adj_close"])
p = p[p.date >= "2006-06-01"]
f = lambda c: p.pivot(index="date", columns="ticker", values=c).sort_index()
C, V, A = f("close"), f("volume"), f("adj_close")
ret = A.pct_change(fill_method=None)
dv = C * V
rk = dv.rolling(LOOK, min_periods=LOOK).rank(method="average")   # t 日在 {t-49..t} 中的名次（1 = 最低）
mem = pd.read_parquet(os.path.join(D, "sp", "membership_intervals.parquet"))
mem["end"] = mem["end"].fillna(pd.Timestamp("2100-01-01"))
inmem = pd.DataFrame(False, index=C.index, columns=C.columns)
for _, m in mem.iterrows():
    if m.ticker in inmem.columns:
        inmem.loc[(inmem.index >= m.start) & (inmem.index < m.end), m.ticker] = True
ok = inmem & (C >= 5) & rk.notna()
hi = ok & (rk >= LOOK - TOPK + 1)
lo = ok & (rk <= TOPK)

idx = C.index
td = idx[(idx >= START) & (idx <= END)]
pos_of = {d: i for i, d in enumerate(idx)}
R = ret.fillna(0.0).values
cols = {c: j for j, c in enumerate(C.columns)}
spyj = cols["SPY"]
sleeve = pd.DataFrame(0.0, index=idx, columns=range(HOLD))   # 每个槽位的日收益（成本后）
gross_sl = pd.DataFrame(0.0, index=idx, columns=range(HOLD))
longx_sl = pd.DataFrame(0.0, index=idx, columns=range(HOLD))  # 多头腿 − SPY 的毛收益（诊断用）
trades = 0; cohorts = 0
first = pos_of[td[0]]
# 形成日 t 的 cohort 在 t+1 收盘建仓，收益从 t+2 开始；要让窗口首日就有满仓，形成日从窗口前 HOLD+1 天起
for ti in range(first - HOLD - 1, pos_of[td[-1]] - 1):
    t = idx[ti]
    L = np.where(hi.iloc[ti].values)[0]
    S = np.where(lo.iloc[ti].values)[0]
    if len(L) < MINN or (not LONGHEDGE and len(S) < MINN):
        continue
    days = list(range(ti + 2, min(ti + 2 + HOLD, len(idx))))
    if not days:
        continue
    g = np.cumprod(1 + R[days][:, L], axis=0).mean(axis=1)
    rl = np.diff(np.concatenate([[1.0], g])) / np.concatenate([[1.0], g[:-1]])
    if LONGHEDGE:
        rs = R[days, spyj]
    else:
        gs = np.cumprod(1 + R[days][:, S], axis=0).mean(axis=1)
        rs = np.diff(np.concatenate([[1.0], gs])) / np.concatenate([[1.0], gs[:-1]])
    spread = rl - rs
    slot = ti % HOLD
    net = spread.copy()
    net[0] -= 2 * COST                       # 建仓日（t+1 收盘）的成本记在第一天
    if len(days) == HOLD:
        net[-1] -= 2 * COST                  # 平仓
    sleeve.iloc[days, slot] += net
    gross_sl.iloc[days, slot] += spread
    longx_sl.iloc[days, slot] += rl - R[days, spyj]
    trades += len(L) + (0 if LONGHEDGE else len(S)); cohorts += 1

r = sleeve.loc[td].mean(axis=1)
gross = gross_sl.loc[td].mean(axis=1)
longx = longx_sl.loc[td].mean(axis=1)
spy_px = A["SPY"].dropna(); spy = spy_px.pct_change()
spy_close = spy_px.loc[START:END]
sample = f"{td[0]:%Y-%m}->{td[-1]:%Y-%m}"
rep = lib.report(K, r, r, 252, spy_close, spy.loc[td], trades, sample)
common.non_bear(rep, r, spy, spy_close)
rep["diag"] = {"cohorts": cohorts, "avg_long_names": float(hi.loc[td].sum(axis=1).mean()), "avg_short_names": float(lo.loc[td].sum(axis=1).mean()),
               "gross_ann": float(gross.mean() * 252), "gross_sharpe_full": lib.sharpe(gross, 252),
               "gross_screen_sharpe": lib.sharpe(lib.split80(gross)[0], 252), "gross_holdout_sharpe": lib.sharpe(lib.split80(gross)[1], 252),
               "long_minus_spy_gross_ann": float(longx.mean() * 252), "long_minus_spy_gross_sharpe": lib.sharpe(longx, 252),
               "net_ann": float(r.mean() * 252), "net_vol_ann": float(r.std() * np.sqrt(252)),
               "corr_with_spy": float(np.corrcoef(r, spy.loc[td])[0, 1])}
rep["catalog"] = common.catalog_fields(rep, trades)
common.write(HERE, K, rep)
print(rep["diag"]); print(rep["catalog"])
