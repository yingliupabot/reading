"""2026-12-05（claude 第二轮）：r81 TASC 2026.10 Katsanos 低风险 ETF 策略（RSMK + RSI 回撤 + 相关过滤，自拟参数版）。规则见 PRE_REGISTER.md。
用法：python3 backtest_r81.py DATA [--spyfill]   （--spyfill = 预先定死的 r81b 抢救：空余资金持 SPY）
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib, common
from lib import COST

FILL = "--spyfill" in sys.argv
K = "r81b-tasc-katsanos-etf-rsmk-spyfill" if FILL else "r81-tasc-katsanos-etf-rsmk"
START, END = "2006-12-04", "2026-12-03"
SLOTS, MAXH = 10, 30
EXCL = set("EQR CCEP BBT PSKY BHGE FB LB ABX NE S STI CR UN NFX BBBY APC INFO TEN SPY".split())

p = pd.read_parquet(os.path.join(D, "sp", "prices.parquet"), columns=["date", "ticker", "close", "volume", "adj_close"])
mem = pd.read_parquet(os.path.join(D, "sp", "membership_intervals.parquet"))
U = sorted(set(p.ticker.unique()) - set(mem.ticker) - EXCL)
p = p[p.ticker.isin(U + ["SPY"]) & (p.date >= "2004-01-01")]
f = lambda c: p.pivot(index="date", columns="ticker", values=c).sort_index()
C, V, A = f("close"), f("volume"), f("adj_close")
ret = A.pct_change(fill_method=None)
td = A.index[(A.index >= START) & (A.index <= END)]

rel = np.log(A[U].div(A["SPY"], axis=0))
rsmk = (100 * (rel - rel.shift(35))).ewm(span=4, adjust=False).mean()
def rsi(x, n=10):
    d = x.diff(); up = d.clip(lower=0); dn = -d.clip(upper=0)
    au = up.ewm(alpha=1 / n, adjust=False).mean(); ad = dn.ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + au / ad)
R10 = rsi(A[U])
corr = ret[U].rolling(50).corr(ret["SPY"])
ema5 = A[U].ewm(span=5, adjust=False).mean(); sma15 = A[U].rolling(15).mean()
trend = (ema5 > sma15) & (ema5.shift(5) > sma15.shift(5))
roc6 = A["SPY"] / A["SPY"].shift(6) - 1
dvol5 = (C[U] * V[U]).rolling(5).mean()
hist = A[U].notna().rolling(260).sum() >= 260
mfilt = pd.DataFrame({u: roc6 > -0.06 for u in U})
corr_ok = (mfilt & (corr >= 0.5)) | (~mfilt & (corr <= -0.2))
entry = ((rsmk > rsmk.rolling(50).mean()) & (rsmk > 3) & (rsmk >= rsmk.rolling(4).max()) & (rsmk < 25)
         & ((R10 < 35).rolling(20).max() > 0) & (R10 > R10.shift(3)) & trend & corr_ok & (dvol5 >= 5e6) & hist)
exit_sig = (corr >= 0.5) & (rsmk < -3)

pos = {}; entry_px = {}; trades = 0; trade_rets = []
W = pd.DataFrame(0.0, index=td, columns=U + ["SPY"])
for t in td:
    for u in list(pos):
        pos[u] += 1
        gain = A.at[t, u] / entry_px[u] - 1
        if bool(exit_sig.at[t, u]) or pos[u] >= MAXH or gain >= 0.25 or np.isnan(A.at[t, u]):
            trade_rets.append(gain); del pos[u]; del entry_px[u]
    free = SLOTS - len(pos)
    if free > 0:
        row = entry.loc[t]
        cand = [u for u in row.index[row.values] if u not in pos]
        cand = sorted(cand, key=lambda u: -rsmk.at[t, u])[:free]
        for u in cand:
            pos[u] = 0; entry_px[u] = A.at[t, u]; trades += 1
    for u in pos:
        W.at[t, u] = 1.0 / SLOTS
    if FILL:
        W.at[t, "SPY"] = 1.0 - len(pos) / SLOTS
Wh = W.shift(1).fillna(0.0)
rr = ret.loc[td, U + ["SPY"]].fillna(0.0)
gross = (Wh * rr).sum(axis=1)
drift = (Wh * (1 + rr)).div(1 + gross, axis=0)
turn = (W - drift).abs().sum(axis=1)
r = gross - COST * turn
spy_px = A["SPY"].dropna(); spy = spy_px.pct_change()
spy_close = spy_px.loc[START:END]
rep = lib.report(K, r, r, 252, spy_close, spy.loc[td], trades, f"{td[0]:%Y-%m}->{td[-1]:%Y-%m}")
common.non_bear(rep, r, spy, spy_close)
tr = pd.Series(trade_rets)
rep["diag"] = {"universe": len(U), "avg_deployed_etf": float(Wh[U].sum(axis=1).mean()), "trade_mean": float(tr.mean()), "trade_hit": float((tr > 0).mean()),
               "gross_sharpe_full": lib.sharpe(gross, 252), "gross_screen_sharpe": lib.sharpe(lib.split80(gross)[0], 252),
               "gross_holdout_sharpe": lib.sharpe(lib.split80(gross)[1], 252)}
rep["catalog"] = common.catalog_fields(rep, trades)
common.write(HERE, K, rep)
print(rep["diag"]); print(rep["catalog"])
