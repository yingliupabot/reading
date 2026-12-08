"""第三批：r111b 加速双动量周频版、r115 FAA（DBC→GLD）、r116 风险平价 + 趋势（8 资产，无 DBC）。规则见 PRE_REGISTER.md 第三批。"""
import numpy as np, pandas as pd
import lib

START, END = "2007-01-01", "2026-11-30"
T = ["SPY", "EFA", "EEM", "SHY", "IEF", "TLT", "LQD", "GLD", "VNQ"]
c = lib.load_closes(T)
rf_d, _ = lib.rf_daily_series(c.index)
r = c.pct_change(fill_method=None)
spy_d = r["SPY"].fillna(0.0)
me = lib.month_end_mask(c.index); we = lib.week_end_mask(c.index)
sel = c.loc["2006-12-01":END].index
def ret(n): return c / c.shift(n) - 1

# r111b
score = ret(21) + ret(63) + ret(126)
rows = {}
for d in sel[we.loc[sel].values]:
    s = score.loc[d, ["SPY", "EFA"]]; best = s.idxmax()
    pick = best if s[best] > 0 else "TLT"
    rows[d] = {t: 1.0 if t == pick else 0.0 for t in ["SPY", "EFA", "TLT"]}
tgt = pd.DataFrame.from_dict(rows, orient="index")
port, to, _ = lib.run_daily(tgt, c[["SPY", "EFA", "TLT"]], rf_d)
tr = int((to.loc[START:END] > 1e-9).sum())
out = lib.evaluate(port, spy_d, c, START, END, "W", "r111b-accelerating-dual-momentum-weekly", turnover=to, n_trades=tr,
                   extra={"weeks_held": {k: int(v) for k, v in tgt.loc[START:END].idxmax(axis=1).value_counts().items()}})
lib.write("r111b-accelerating-dual-momentum-weekly", out)

# r115 FAA
U = ["SPY", "EFA", "EEM", "SHY", "IEF", "GLD", "VNQ"]
m84 = ret(84); v84 = r.rolling(84).std()
rows = {}
for d in sel[me.loc[sel].values]:
    win = r[U].loc[:d].iloc[-84:]
    cm = win.corr().values.copy(); np.fill_diagonal(cm, np.nan)
    mc = pd.Series(np.nanmean(cm, axis=1), index=U)
    rm = m84.loc[d, U].rank(ascending=False); rv = v84.loc[d, U].rank(ascending=True); rc = mc.rank(ascending=True)
    sc = 1.0 * rm + 0.5 * rv + 0.5 * rc
    picks = sc.sort_values(kind="mergesort").index[:3]
    rows[d] = {t: (1 / 3 if (t in picks and m84.loc[d, t] > 0) else 0.0) for t in U}
tgt = pd.DataFrame.from_dict(rows, orient="index")
port, to, _ = lib.run_daily(tgt, c[U], rf_d)
tr = int((to.loc[START:END] > 1e-9).sum())
out = lib.evaluate(port, spy_d, c, START, END, "M", "r115-faa-gld", turnover=to, n_trades=tr,
                   extra={"avg_invested": float(tgt.loc[START:END].sum(axis=1).mean())})
lib.write("r115-faa-gld", out)

# r116 risk parity trend
U = ["SPY", "EFA", "EEM", "TLT", "IEF", "LQD", "GLD", "VNQ"]
v60 = r.rolling(60).std(); sma200 = c.rolling(200).mean()
rows = {}
for d in sel[me.loc[sel].values]:
    iv = 1 / v60.loc[d, U]; w = iv / iv.sum()
    rows[d] = {t: float(w[t]) if c.loc[d, t] > sma200.loc[d, t] else 0.0 for t in U}
tgt = pd.DataFrame.from_dict(rows, orient="index")
port, to, _ = lib.run_daily(tgt, c[U], rf_d)
tr = int((to.loc[START:END] > 1e-9).sum())
out = lib.evaluate(port, spy_d, c, START, END, "M", "r116-risk-parity-trend-8", turnover=to, n_trades=tr,
                   extra={"avg_invested": float(tgt.loc[START:END].sum(axis=1).mean())})
lib.write("r116-risk-parity-trend-8", out)
