"""2026-12-04：r65 S&P 500 航空股节前（Quantpedia 2026-09 JETS 节前规则的时点成分股改编）；--salvage 跑 r65b（D−5→D+8）。
规则见 PRE_REGISTER.md。用法：python3 backtest_r65.py DATA [--salvage]
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib, common
from lib import COST

SALV = "--salvage" in sys.argv
K = "r65b-sp500-airlines-holiday-d8" if SALV else "r65-sp500-airlines-preholiday"
START, END = "2006-01-03", "2026-12-03"
AIR = ["LUV", "DAL", "AAL", "UAL", "ALK"]
mem = pd.read_parquet(os.path.join(D, "sp", "membership_intervals.parquet"))
mem = mem[mem.ticker.isin(AIR)].copy(); mem["end"] = mem["end"].fillna(pd.Timestamp("2100-01-01"))
panel = lib.load_panel()
A = panel[AIR + ["SPY"]]
spy_px = A["SPY"].dropna(); spy = spy_px.pct_change()
td_all = spy_px.index
td = td_all[(td_all >= START) & (td_all <= END)]
hol = common.holiday_closures(td_all)
pos_idx = {t: i for i, t in enumerate(td_all)}
hold = pd.Series(False, index=td_all)      # hold_t：t 日收益是否持有（t−1 收盘已在仓）
for dm1 in hol:                             # dm1 = D−1
    i = pos_idx[dm1]
    lo, hi = i - 3, (i + 8 if SALV else i)  # 持有 D−4..D−1（买在 D−5 收盘）；r65b 持有到 D+8 收盘
    hold.iloc[max(lo, 0):min(hi, len(td_all) - 1) + 1] = True
hold = hold.loc[td]
ret = A[AIR].pct_change(fill_method=None).loc[td]
inmem = pd.DataFrame({a: [(mem[(mem.ticker == a)].apply(lambda r: (r.start <= t) & (r.end > t), axis=1).any())
                          for t in td] for a in AIR}, index=td)
# 篮子成员按前一日收盘（买入时点）的成员身份，避免当天进出指数的前视
memb = inmem.shift(1).fillna(False).astype(bool) & ret.notna()
basket = ret.where(memb).mean(axis=1).fillna(0.0)
w = hold.astype(float)
turn = (w - w.shift(1).fillna(0.0)).abs()
gross = w * basket
r = gross - COST * turn
legs = int((w.diff() > 0).sum() + (w.iloc[0] > 0))
spy_close = spy_px.loc[START:END]
sample = f"{td[0]:%Y-%m}->{td[-1]:%Y-%m}"
rep = lib.report(K, r, r, 252, spy_close, spy.loc[td], legs, sample)
common.non_bear(rep, r, spy, spy_close)
rep["diag"] = {"hold_days": int(hold.sum()), "gross_mean_on_days": float(gross[hold].mean()),
               "gross_sharpe_full": lib.sharpe(gross, 252), "gross_screen_sharpe": lib.sharpe(lib.split80(gross)[0], 252),
               "avg_basket_n": float(memb[hold].sum(axis=1).mean()),
               "sub_2015_05_on_gross": lib.sharpe(gross.loc["2015-05":"2026-05"], 252)}
rep["catalog"] = common.catalog_fields(rep, legs)
common.write(HERE, K, rep)
print(rep["diag"]); print(rep["catalog"])
