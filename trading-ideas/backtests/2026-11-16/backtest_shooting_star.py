"""r20-shooting-star — 流星线反转做空，SPY 日线版（je-suis-tm/quant-trading）。
Spec: PRE_REGISTER.md §3f. 信号：5日收益>0 且收盘>20日均线；上影>=2x实体；实体<=30%区间；
下影<=0.5x实体；实体位于区间下1/3。次日开盘做空，持有5个交易日后收盘平仓；持仓期信号跳过。
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
from lib import report

ohlc = pd.read_csv('SPY_ohlc.csv', index_col=0, parse_dates=True)
cal = ohlc.index
spy_px = pd.read_csv('SPY_daily.csv', index_col=0, parse_dates=True)['Adj Close']
spy_ret = spy_px.pct_change()
bil = pd.read_csv('BIL_daily.csv', index_col=0, parse_dates=True)['Adj Close']
bil_ret = bil.pct_change().reindex(cal).fillna(0.0)

O, H, L, C = ohlc['Open'], ohlc['High'], ohlc['Low'], ohlc['Close']
body = (C - O).abs()
upper_sh = H - pd.concat([O, C], axis=1).max(axis=1)
lower_sh = pd.concat([O, C], axis=1).min(axis=1) - L
rng = H - L
ma20 = C.rolling(20).mean()
ret5 = C / C.shift(5) - 1

sig = ((ret5 > 0) & (C > ma20) &
       (upper_sh >= 2 * body) &
       (body <= 0.30 * rng) &
       (lower_sh <= 0.5 * body) &
       ((pd.concat([O, C], axis=1).max(axis=1) - L) <= rng / 3.0))
sig = sig.fillna(False)
print('raw signals:', int(sig.sum()))

strat = bil_ret.copy()
legs = 0
i = 0
idx = list(cal)
while i < len(idx):
    day = idx[i]
    if not sig.loc[day]:
        i += 1
        continue
    # entry next trading day open
    if i + 1 >= len(idx):
        break
    entry_day = idx[i + 1]
    exit_idx = min(i + 5, len(idx) - 1)  # hold 5 trading days: entry day + 4
    exit_day = idx[exit_idx]
    # entry day return: short open->close minus entry cost
    strat.loc[entry_day] = -(C.loc[entry_day] / O.loc[entry_day] - 1) - 0.0005
    for j in range(i + 2, exit_idx + 1):
        d = idx[j]
        strat.loc[d] = -(C.loc[d] / C.loc[idx[j - 1]] - 1)
    strat.loc[exit_day] -= 0.0005  # exit cost
    legs += 1
    i = exit_idx + 1  # skip signals while holding

strat = strat.loc['2006-01-03':'2026-11-13'].dropna()
print('traded signals (legs):', legs)
print('strat daily n:', len(strat), strat.index.min().date(), '->', strat.index.max().date())
out = report('r20-shooting-star', strat, strat, 252, spy_px, spy_ret.loc[strat.index], legs,
             '2006-01->2026-11')
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open('results_shooting_star.json', 'w'), indent=2, ensure_ascii=False)
