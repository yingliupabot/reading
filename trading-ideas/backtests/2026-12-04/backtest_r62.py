"""2026-12-04：r62 节前效应 SPY（Ariel 1990）；--salvage 跑 r62b 节前日 ∪ TOM 窗口。规则见 PRE_REGISTER.md。
用法：python3 backtest_r62.py DATA [--salvage]
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib, common
from lib import COST

SALV = "--salvage" in sys.argv
K = "r62b-spy-preholiday-plus-tom" if SALV else "r62-spy-preholiday"
START, END = "2006-01-03", "2026-12-03"
panel = lib.load_panel()
spy_px = panel["SPY"].dropna()
spy = spy_px.pct_change()
td_all = spy_px.index
hol = common.holiday_closures(td_all)
td = td_all[(td_all >= START) & (td_all <= END)]
pre = pd.Series(False, index=td); pre.loc[pre.index.isin(list(hol.keys()))] = True
hold = pre.copy()
if SALV:
    s = td.to_series(); per = s.dt.to_period("M")
    rank_fwd = s.groupby(per).cumcount()             # 0 = 当月第一个交易日
    rank_bwd = s.groupby(per).cumcount(ascending=False)  # 0 = 当月最后一个交易日
    tom = (rank_fwd <= 2) | (rank_bwd == 0)
    hold = hold | tom
w = hold.astype(float)                  # w_t = t 日收盘到收盘的持仓（t−1 收盘买入）
turn = (w - w.shift(1).fillna(0.0)).abs()
# 当天收益在持仓下获得；换手发生在 t−1 收盘（进场）或 t 收盘之后（离场，记到下一天的 diff 上）——按日 diff 计成本
r = w * spy.loc[td] - COST * turn
gross = w * spy.loc[td]
legs = int(((w.diff() > 0) | ((w > 0) & (w.shift(1).isna()))).sum())
spy_close = spy_px.loc[START:END]
sample = f"{td[0]:%Y-%m}->{td[-1]:%Y-%m}"
rep = lib.report(K, r, r, 252, spy_close, spy.loc[td], legs, sample)
common.non_bear(rep, r, spy, spy_close)
on = gross[hold]
rep["diag"] = {"hold_days": int(hold.sum()), "frac_days": float(hold.mean()),
               "gross_mean_on_days": float(on.mean()), "spy_mean_all_days": float(spy.loc[td].mean()),
               "gross_sharpe_full": lib.sharpe(gross, 252), "preholiday_days": int(pre.sum()),
               "gross_screen_sharpe": lib.sharpe(lib.split80(gross)[0], 252)}
rep["catalog"] = common.catalog_fields(rep, legs)
common.write(HERE, K, rep)
print(rep["diag"]); print(rep["catalog"])
