"""第四批：r117 HYG/IEF 信用比值开关、r118 XLY/XLP 比值开关（周频）。规则见 PRE_REGISTER.md 第四批。"""
import numpy as np, pandas as pd
import lib

END = "2026-11-30"
T = ["SPY", "IEF", "HYG", "XLY", "XLP"]
c = lib.load_closes(T)
rf_d, _ = lib.rf_daily_series(c.index)
spy_d = c["SPY"].pct_change(fill_method=None).fillna(0.0)
we = lib.week_end_mask(c.index)

for name, num, den, off, start in [("r117-hyg-ief-credit-switch", "HYG", "IEF", "IEF", "2007-10-01"),
                                   ("r118-xly-xlp-ratio-switch", "XLY", "XLP", "XLP", "2007-01-01")]:
    q = c[num] / c[den]; s = q.rolling(120).mean()
    sel = c.loc[:END].index
    rows = {}
    for d in sel[we.loc[sel].values]:
        if np.isnan(s.loc[d]):
            continue
        on = q.loc[d] > s.loc[d]
        rows[d] = {"SPY": 1.0 if on else 0.0, off: 0.0 if on else 1.0}
    tgt = pd.DataFrame.from_dict(rows, orient="index").loc[pd.Timestamp(start) - pd.Timedelta(days=10):]
    port, to, _ = lib.run_daily(tgt, c[["SPY", off]], rf_d)
    tr = int((to.loc[start:END] > 1e-9).sum())
    out = lib.evaluate(port, spy_d, c, start, END, "W", name, turnover=to, n_trades=tr,
                       extra={"spy_share": float((tgt.loc[start:END, "SPY"] > 0).mean())})
    lib.write(name, out)
