"""2026-12-04：r67 FOMC 周期偶数周持有 SPY（Cieslak, Morse & Vissing-Jorgensen 2019）；--salvage 跑 r67b（其余日子持 TLT）。
规则见 PRE_REGISTER.md。用法：python3 backtest_r67.py DATA [--salvage]
FOMC 例会决议日（预定会议最后一天；临时会议/电话会不算）：2008–2020 逐年取自美联储 fomchistoricalYYYY.htm，
2021–2026 取自 fomccalendars.htm，2005–2007 取自 Wikipedia "History of Federal Open Market Committee actions"；
2020-03-17/18 例会取消（不算），2021–2024 与 borisjoffe/FOMC-dates.js 的 dates.csv 核对。
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib, common
from lib import COST

FOMC = """
2005-02-02 2005-03-22 2005-05-03 2005-06-30 2005-08-09 2005-09-20 2005-11-01 2005-12-13
2006-01-31 2006-03-28 2006-05-10 2006-06-29 2006-08-08 2006-09-20 2006-10-25 2006-12-12
2007-01-31 2007-03-21 2007-05-09 2007-06-28 2007-08-07 2007-09-18 2007-10-31 2007-12-11
2008-01-30 2008-03-18 2008-04-30 2008-06-25 2008-08-05 2008-09-16 2008-10-29 2008-12-16
2009-01-28 2009-03-18 2009-04-29 2009-06-24 2009-08-12 2009-09-23 2009-11-04 2009-12-16
2010-01-27 2010-03-16 2010-04-28 2010-06-23 2010-08-10 2010-09-21 2010-11-03 2010-12-14
2011-01-26 2011-03-15 2011-04-27 2011-06-22 2011-08-09 2011-09-21 2011-11-02 2011-12-13
2012-01-25 2012-03-13 2012-04-25 2012-06-20 2012-08-01 2012-09-13 2012-10-24 2012-12-12
2013-01-30 2013-03-20 2013-05-01 2013-06-19 2013-07-31 2013-09-18 2013-10-30 2013-12-18
2014-01-29 2014-03-19 2014-04-30 2014-06-18 2014-07-30 2014-09-17 2014-10-29 2014-12-17
2015-01-28 2015-03-18 2015-04-29 2015-06-17 2015-07-29 2015-09-17 2015-10-28 2015-12-16
2016-01-27 2016-03-16 2016-04-27 2016-06-15 2016-07-27 2016-09-21 2016-11-02 2016-12-14
2017-02-01 2017-03-15 2017-05-03 2017-06-14 2017-07-26 2017-09-20 2017-11-01 2017-12-13
2018-01-31 2018-03-21 2018-05-02 2018-06-13 2018-08-01 2018-09-26 2018-11-08 2018-12-19
2019-01-30 2019-03-20 2019-05-01 2019-06-19 2019-07-31 2019-09-18 2019-10-30 2019-12-11
2020-01-29 2020-04-29 2020-06-10 2020-07-29 2020-09-16 2020-11-05 2020-12-16
2021-01-27 2021-03-17 2021-04-28 2021-06-16 2021-07-28 2021-09-22 2021-11-03 2021-12-15
2022-01-26 2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14
2023-02-01 2023-03-22 2023-05-03 2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13
2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18
2025-01-29 2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10
2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16 2026-10-28 2026-12-09
"""
SALV = "--salvage" in sys.argv
K = "r67b-fomc-even-weeks-tlt-fill" if SALV else "r67-spy-fomc-cycle-even-weeks"
START, END = "2006-01-03", "2026-12-03"
meet = pd.to_datetime(FOMC.split())
assert meet.is_monotonic_increasing and len(meet) == 22 * 8 - 1
panel = lib.load_panel()
spy_px = panel["SPY"].dropna(); spy = spy_px.pct_change(); tlt = panel["TLT"].pct_change(fill_method=None)
td_all = spy_px.index
m_idx = np.array([td_all.searchsorted(m) for m in meet])        # t=0 的交易日位置
pos = np.arange(len(td_all))
# 每个交易日用最近一次 (m_idx − 1) <= pos 的会议计时：cycle t = pos − m_idx
k = np.searchsorted(m_idx - 1, pos, side="right") - 1
t = np.where(k >= 0, pos - m_idx[np.clip(k, 0, None)], 10**6)
week = np.where((t >= -1) & (t <= 33), (t + 1) // 5, -1)       # [-1,3]->0, [4,8]->1, ...
even = pd.Series((week >= 0) & (week % 2 == 0), index=td_all)
td = td_all[(td_all >= START) & (td_all <= END)]
w = even.loc[td].astype(float)                                   # w_t：t 日收益是否持 SPY
wT = (1 - w) if SALV else 0 * w
gross = w * spy.loc[td] + wT * tlt.loc[td].fillna(0.0)
turn = ((w - w.shift(1)).abs() + (wT - wT.shift(1)).abs()).fillna(w.iloc[0] + wT.iloc[0])
r = gross - COST * turn
legs = int((w.diff() > 0).sum() + (w.iloc[0] > 0))
spy_close = spy_px.loc[START:END]
sample = f"{td[0]:%Y-%m}->{td[-1]:%Y-%m}"
rep = lib.report(K, r, r, 252, spy_close, spy.loc[td], legs, sample)
common.non_bear(rep, r, spy, spy_close)
s = spy.loc[td]; wk = pd.Series(week, index=td_all).loc[td]
rep["diag"] = {"frac_even": float(w.mean()), "even_mean": float(s[w > 0].mean()), "odd_mean": float(s[(w == 0)].mean()),
               "by_week_mean_bp": {int(i): round(float(s[wk == i].mean()) * 1e4, 2) for i in range(-1, 7)},
               "gross_sharpe_full": lib.sharpe(gross, 252), "gross_screen_sharpe": lib.sharpe(lib.split80(gross)[0], 252),
               "gross_holdout_sharpe": lib.sharpe(lib.split80(gross)[1], 252),
               "n_meetings_in_window": int(((meet >= START) & (meet <= END)).sum())}
rep["catalog"] = common.catalog_fields(rep, legs)
common.write(HERE, K, rep)
print(rep["diag"]); print(rep["catalog"])
