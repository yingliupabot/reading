"""r20-payday-16th — 发薪日异象：每月 16 日持有 SPY（Ma & Pratt；Quantpedia）。
Spec: PRE_REGISTER.md §3d. 目标日 = 每月 16 日（非交易日顺延至下一交易日）；
前一交易日收盘买入、目标日收盘卖出；其余时间现金（BIL）；入场与出场各 5bps。
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
from lib import report

spy_px = pd.read_csv('SPY_daily.csv', index_col=0, parse_dates=True)['Adj Close']
spy_ret = spy_px.pct_change()
cal = spy_px.index
bil = pd.read_csv('BIL_daily.csv', index_col=0, parse_dates=True)['Adj Close']
bil_ret = bil.pct_change().reindex(cal).fillna(0.0)

strat = bil_ret.copy()
legs = 0
trades = []
for y in range(2006, 2027):
    for m in range(1, 13):
        if y == 2026 and m > 10:
            break  # Nov 2026 target day (Nov 16) has no data yet
        day16 = pd.Timestamp(y, m, 16)
        tgt_idx = cal.searchsorted(day16)
        if tgt_idx >= len(cal):
            break
        tgt = cal[tgt_idx]
        if tgt_idx == 0:
            continue
        entry = cal[tgt_idx - 1]
        strat.loc[entry] -= 0.0005
        strat.loc[tgt] = (spy_px.loc[tgt] / spy_px.loc[entry] - 1) - 0.0005
        legs += 1
        trades.append((entry.date(), tgt.date()))

strat = strat.loc['2006-01-03':'2026-10-16'].dropna()
print('trades:', legs, '| first:', trades[0], '| last:', trades[-1])
print('strat daily n:', len(strat), strat.index.min().date(), '->', strat.index.max().date())
out = report('r20-payday-16th', strat, strat, 252, spy_px, spy_ret.loc[strat.index], legs,
             '2006-01->2026-10')
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open('results_payday_16th.json', 'w'), indent=2, ensure_ascii=False)
