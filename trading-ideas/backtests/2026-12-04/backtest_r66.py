"""2026-12-04：r66 TLT 20 日均线趋势（TradingView Botnet101 脚本改编）；--salvage 跑 r66b（离场持 SPY）。规则见 PRE_REGISTER.md。
用法：python3 backtest_r66.py DATA [--salvage]
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib, common
from lib import COST

SALV = "--salvage" in sys.argv
K = "r66b-tlt-sma20-spy-switch" if SALV else "r66-tlt-sma20-trend"
START, END = "2006-01-03", "2026-12-03"
panel = lib.load_panel()
tlt_px = panel["TLT"].dropna(); spy_px = panel["SPY"].dropna()
tlt = tlt_px.pct_change(); spy = spy_px.pct_change()
td = spy_px.index[(spy_px.index >= START) & (spy_px.index <= END)]
on = (tlt_px > tlt_px.rolling(20).mean()).astype(float).reindex(td)
wT = on.shift(1).fillna(0.0)                 # t 日收益用 t−1 收盘信号
wS = (1 - wT) if SALV else 0 * wT
gross = wT * tlt.loc[td] + wS * spy.loc[td]
turn = (wT.diff().abs() + wS.diff().abs()).fillna(wT.iloc[0] + wS.iloc[0])
r = gross - COST * turn
legs = int((wT.diff() > 0).sum() + (wT.iloc[0] > 0))
spy_close = spy_px.loc[START:END]
sample = f"{td[0]:%Y-%m}->{td[-1]:%Y-%m}"
rep = lib.report(K, r, r, 252, spy_close, spy.loc[td], legs, sample)
common.non_bear(rep, r, spy, spy_close)
gs = lib.split80(gross)[0]; ts = lib.split80(tlt.loc[td])[0]
rep["diag"] = {"frac_in_tlt": float(wT.mean()), "gross_screen_sharpe": lib.sharpe(gs, 252), "tlt_bh_screen_sharpe": lib.sharpe(ts, 252),
               "tlt_bh_full_sharpe": lib.sharpe(tlt.loc[td], 252), "tlt_bh_cum": lib.cumret(tlt.loc[td])}
rep["catalog"] = common.catalog_fields(rep, legs)
common.write(HERE, K, rep)
print(rep["diag"]); print(rep["catalog"])
