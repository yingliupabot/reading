"""r108 波动率管理 SPY（Moreira & Muir 2017，quant-100 041）与 r109 下行波动率管理 SPY（Qiao et al. 2020，quant-100 044）。
规则见 PRE_REGISTER.md。月末收盘定仓，月频收益进 gate。"""
import numpy as np, pandas as pd
import lib

START, END = "2007-01-01", "2026-11-30"
c = lib.load_closes(["SPY"])
rf_d, _ = lib.rf_daily_series(c.index)
r = c["SPY"].pct_change(fill_method=None)
me = lib.month_end_mask(c.index)

vol21 = r.rolling(21).std() * np.sqrt(252)
dv = np.sqrt((r.clip(upper=0) ** 2).rolling(21).mean() * 252)
spy_d = r.fillna(0.0)

for name, x, tgt in [("r108-spy-volatility-managed", vol21, 0.12), ("r109-spy-downside-vol-managed", dv, 0.08)]:
    w = np.minimum(1.0, tgt / x)
    target = pd.DataFrame({"SPY": w.where(me)}).loc["2006-12-01":]
    target = target[target.index.isin(c.index[me.values])]
    port, to, _ = lib.run_daily(target, c[["SPY"]], rf_d)
    tr = int((to.loc[START:END] > 1e-9).sum())
    out = lib.evaluate(port, spy_d, c, START, END, "M", name, turnover=to, n_trades=tr,
                       extra={"avg_spy_weight": float(target["SPY"].loc[START:END].mean())})
    lib.write(name, out)
