"""r110 波动率目标 60/40（Harvey et al. 2018，quant-100 048）。日频，规则见 PRE_REGISTER.md。"""
import numpy as np, pandas as pd
import lib

START, END = "2007-01-03", "2026-11-30"
c = lib.load_closes(["SPY", "IEF"])
rf_d, _ = lib.rf_daily_series(c.index)
r = c.pct_change(fill_method=None)
base = 0.6 * r["SPY"] + 0.4 * r["IEF"]
pv = base.rolling(60).std() * np.sqrt(252)
scale_t = np.minimum(1.0, 0.08 / pv)

held = None; rows = {}
for d in c.loc["2006-12-01":END].index:
    s = scale_t.loc[d]
    if np.isnan(s):
        continue
    if held is None or abs(s - held) > 0.10:
        held = s; rows[d] = {"SPY": 0.6 * s, "IEF": 0.4 * s}
target = pd.DataFrame.from_dict(rows, orient="index")
port, to, _ = lib.run_daily(target, c[["SPY", "IEF"]], rf_d)
tr = int((to.loc[START:END] > 1e-9).sum())
w = target.reindex(c.index).ffill()
out = lib.evaluate(port, r["SPY"].fillna(0.0), c, START, END, "D", "r110-vol-target-60-40", turnover=to, n_trades=tr,
                   extra={"avg_scale": float((w.sum(axis=1)).loc[START:END].mean())})
lib.write("r110-vol-target-60-40", out)
