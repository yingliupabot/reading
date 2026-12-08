"""r111 加速双动量（EngineeredPortfolio 2018，quant-100 025：SPY/EFA，score = ret21+ret63+ret126，score≤0 持 TLT）。月频。"""
import numpy as np, pandas as pd
import lib

START, END = "2007-01-01", "2026-11-30"
T = ["SPY", "EFA", "TLT"]
c = lib.load_closes(T)
rf_d, _ = lib.rf_daily_series(c.index)
me = lib.month_end_mask(c.index)
def ret(n): return c / c.shift(n) - 1
score = ret(21) + ret(63) + ret(126)
rows = {}
for d in c.index[me.values]:
    if d < pd.Timestamp("2006-12-01") or d > pd.Timestamp(END):
        continue
    s = score.loc[d, ["SPY", "EFA"]]
    best = s.idxmax()
    pick = best if s[best] > 0 else "TLT"
    rows[d] = {t: 1.0 if t == pick else 0.0 for t in T}
target = pd.DataFrame.from_dict(rows, orient="index")
port, to, _ = lib.run_daily(target, c[T], rf_d)
tr = int((to.loc[START:END] > 1e-9).sum())
hold = target.loc[START:END].idxmax(axis=1).value_counts().to_dict()
out = lib.evaluate(port, c["SPY"].pct_change(fill_method=None).fillna(0.0), c, START, END, "M", "r111-accelerating-dual-momentum",
                   turnover=to, n_trades=tr, extra={"months_held": {k: int(v) for k, v in hold.items()}})
lib.write("r111-accelerating-dual-momentum", out)
