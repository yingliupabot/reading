"""2026-12-05（claude 第二轮）：r79 SPY 财报日历季节性 Composite No. 4（Quantpedia 2026-12-04）。规则见 PRE_REGISTER.md。
用法：python3 backtest_r79.py DATA [--shy]   （--shy = 预先定死的 r79b 抢救：空仓月持 SHY）
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib, common
from lib import COST

SHY = "--shy" in sys.argv
K = "r79b-spy-earnings-calendar-composite4-shy" if SHY else "r79-spy-earnings-calendar-composite4"
START_M, END_M = "2006-12", "2026-11"

px = lib.load_panel(start="2005-01-01")[["SPY", "SHY"]].dropna()
dret = px.pct_change()
me = px.groupby(px.index.to_period("M")).tail(1)
mret = me.pct_change(); mret.index = me.index.to_period("M")
months = pd.period_range(START_M, END_M, freq="M")

def hold_spy(m):
    mo = m.month
    if mo in (1, 4, 7, 10):
        return True
    if mo in (2, 5, 8, 11):
        return bool(mret.at[m - 1, "SPY"] > 0)      # 当季 M1（上个月）收益 > 0
    if mo == 12:
        return bool(mret.at[m - 1, "SPY"] > 0)      # 11 月收益 > 0
    return False                                    # 3/6/9 月空仓

asset_prev = None; legs = 0; mr = []; daily = []
for m in months:
    a = "SPY" if hold_spy(m) else ("SHY" if SHY else None)
    switches = 0
    if a != asset_prev:
        switches = (asset_prev is not None) + (a is not None)   # 卖旧 + 买新，各一腿
    legs += switches
    days = dret.index[dret.index.to_period("M") == m]
    dr = dret.loc[days, a].copy() if a else pd.Series(0.0, index=days)
    if switches:
        dr.iloc[0] -= COST * switches    # 上月末收盘成交，记在本月第一天
    daily.append(dr); mr.append((1 + dr).prod() - 1)
    asset_prev = a
r_d = pd.concat(daily)
r_m = pd.Series(mr, index=months)
spy_m = mret.loc[months, "SPY"]
spy_close = px["SPY"].loc[r_d.index[0]:r_d.index[-1]]
sample = f"{months[0]}->{months[-1]}"
rep = lib.report(K, r_d, r_m, 12, spy_close, spy_m, legs, sample)
common.non_bear(rep, r_d, dret["SPY"], spy_close)
inv = np.mean([hold_spy(m) for m in months])
rep["diag"] = {"months_in_spy": float(inv), "gross_like_daily_sharpe": lib.sharpe(r_d, 252),
               "spy_daily_sharpe": lib.sharpe(dret["SPY"].loc[r_d.index], 252)}
rep["catalog"] = common.catalog_fields(rep, legs)
common.write(HERE, K, rep)
print(rep["diag"]); print(rep["catalog"])
