"""2026-12-04：r68 WTI 期货到期日 D、D+1 做空 SPY（Quantpedia 2026-12）。规则见 PRE_REGISTER.md。
用法：python3 backtest_r68.py DATA
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib, common
from lib import COST

K = "r68-spy-short-wti-expiry"
START, END = "2006-01-03", "2026-12-03"
panel = lib.load_panel()
spy_px = panel["SPY"].dropna(); spy = spy_px.pct_change()
td_all = spy_px.index
exp = []
for per in pd.period_range("2005-12", "2026-12", freq="M"):
    d25 = pd.Timestamp(per.year, per.month, 25)
    if d25 > td_all[-1]:
        break                                             # 数据末尾当月 25 日还没到
    j = td_all.searchsorted(d25, side="right") - 1        # 25 日或之前最近的营业日
    if j - 3 >= 0 and td_all[j].to_period("M") == per:
        exp.append(j - 3)
exp = np.array(exp)
hold = pd.Series(0.0, index=td_all)
for j in exp:
    hold.iloc[j:min(j + 2, len(td_all))] = 1.0           # 空头吃 D、D+1
td = td_all[(td_all >= START) & (td_all <= END)]
w = -hold.loc[td]
turn = (w - w.shift(1)).abs().fillna(w.abs().iloc[0])
gross = w * spy.loc[td]
r = gross - COST * turn
legs = int(((w.diff() < 0)).sum() + (w.iloc[0] < 0))
spy_close = spy_px.loc[START:END]
sample = f"{td[0]:%Y-%m}->{td[-1]:%Y-%m}"
rep = lib.report(K, r, r, 252, spy_close, spy.loc[td], legs, sample)
common.non_bear(rep, r, spy, spy_close)
on = spy.loc[td][w < 0]
rep["diag"] = {"short_days": int((w < 0).sum()), "spy_mean_on_short_days_bp": float(on.mean() * 1e4),
               "spy_mean_all_bp": float(spy.loc[td].mean() * 1e4), "gross_sharpe_full": lib.sharpe(gross, 252),
               "gross_screen_sharpe": lib.sharpe(lib.split80(gross)[0], 252),
               "first_expiries": [str(td_all[j].date()) for j in exp[:3]], "last_expiries": [str(td_all[j].date()) for j in exp[-3:]]}
rep["catalog"] = common.catalog_fields(rep, legs)
common.write(HERE, K, rep)
print(rep["diag"]); print(rep["catalog"])
