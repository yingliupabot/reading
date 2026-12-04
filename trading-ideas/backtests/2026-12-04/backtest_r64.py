"""2026-12-04：r64 行业 SPDR IBS + 区间扩张反转（Concretum 2026 公开描述的自拟透明版）。规则见 PRE_REGISTER.md。
用法：python3 backtest_r64.py DATA [--trend | --norange]   (--trend / --norange = 预先定死的两种 r64b 抢救，按死因二选一)
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib, common
from lib import COST

TREND = "--trend" in sys.argv; NORANGE = "--norange" in sys.argv
K = ("r64b-sector-ibs-range-expansion-trend" if TREND else
     "r64b-sector-ibs-no-range" if NORANGE else "r64-sector-ibs-range-expansion")
START, END = "2006-01-03", "2026-12-03"
U = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY", "XLRE", "XLC"]
SLOTS, MAXH = 3, 5

p = pd.read_parquet(os.path.join(D, "sp", "prices.parquet"))
p = p[p.ticker.isin(U + ["SPY"]) & (p.date >= "2005-01-01")]
f = lambda c: p.pivot(index="date", columns="ticker", values=c).sort_index()
H, Lo, C, A = f("high"), f("low"), f("close"), f("adj_close")
td = A.index[(A.index >= START) & (A.index <= END)]
ret = A.pct_change(fill_method=None)
ibs = (C - Lo) / (H - Lo)
rng = (H - Lo) / C.shift(1)
expand = rng > 1.5 * rng.shift(1).rolling(20).mean()
hist_ok = A[U].notna().rolling(21).sum() >= 21
sig = (ibs[U] < 0.2) & hist_ok
if not NORANGE:
    sig = sig & expand[U]
if TREND:
    spy_ok = A["SPY"] > A["SPY"].rolling(200).mean()
    sig = sig & pd.DataFrame({u: spy_ok for u in U})

pos = {}          # ticker -> days held
W = pd.DataFrame(0.0, index=td, columns=U)   # 持仓权重：t 日收盘决定、t+1 日收益生效（记在 t 日行，后面 shift）
trades = 0; trade_rets = []
entry_px = {}
for i, t in enumerate(td):
    # 1) 先处理出场（t 日收盘）
    for u in list(pos):
        pos[u] += 1
        if C.at[t, u] > H[u].shift(1).at[t] or pos[u] >= MAXH:
            trade_rets.append(A.at[t, u] / entry_px[u] - 1)
            del pos[u]; del entry_px[u]
    # 2) 新信号进场（t 日收盘）
    free = SLOTS - len(pos)
    if free > 0:
        cand = [u for u in U if u not in pos and bool(sig.at[t, u])]
        cand = sorted(cand, key=lambda u: ibs.at[t, u])[:free]
        for u in cand:
            pos[u] = 0; entry_px[u] = A.at[t, u]; trades += 1
    for u in pos:
        W.at[t, u] = 1.0 / SLOTS
Wh = W.shift(1).fillna(0.0)                     # t 日收益用 t−1 收盘的持仓
gross = (Wh * ret.loc[td, U].fillna(0.0)).sum(axis=1)
# 换手：收盘时目标权重相对漂移后权重的变化
drift = Wh * (1 + ret.loc[td, U].fillna(0.0))
drift = drift.div((1 + gross), axis=0)
turn = (W - drift).abs().sum(axis=1)
r = gross - COST * turn
spy_px = A["SPY"].dropna(); spy = spy_px.pct_change()
spy_close = spy_px.loc[START:END]
sample = f"{td[0]:%Y-%m}->{td[-1]:%Y-%m}"
rep = lib.report(K, r, r, 252, spy_close, spy.loc[td], trades, sample)
common.non_bear(rep, r, spy, spy_close)
tr = pd.Series(trade_rets)
rep["diag"] = {"avg_deployed": float(Wh.sum(axis=1).mean()), "trade_mean": float(tr.mean()), "trade_hit": float((tr > 0).mean()),
               "gross_sharpe_full": lib.sharpe(gross, 252), "gross_screen_sharpe": lib.sharpe(lib.split80(gross)[0], 252),
               "gross_holdout_sharpe": lib.sharpe(lib.split80(gross)[1], 252),
               "sub_2018_06_on_net": lib.sharpe(r.loc["2018-06":], 252), "spy_2018_06_on": lib.sharpe(spy.loc[td].loc["2018-06":], 252)}
rep["catalog"] = common.catalog_fields(rep, trades)
common.write(HERE, K, rep)
print(rep["diag"]); print(rep["catalog"])
