"""r20-dual-thrust — Dual Thrust 日内区间突破，SPY 日线近似版（je-suis-tm/quant-trading）。
Spec: PRE_REGISTER.md §3e. Range = max(前日最高-前日收盘, 前日收盘-前日最低)；
上轨 = 当日开盘 + 0.5*Range；下轨 = 当日开盘 - 0.5*Range。触及上轨做多 / 下轨做空，
当日收盘平仓；两轨同触按收盘相对开盘方向取一边。未复权 OHLC。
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

strat = bil_ret.copy()
legs = 0
n_long = n_short = n_both = 0
for i in range(1, len(cal)):
    prev, day = cal[i - 1], cal[i]
    rng = max(ohlc.loc[prev, 'High'] - ohlc.loc[prev, 'Close'],
              ohlc.loc[prev, 'Close'] - ohlc.loc[prev, 'Low'])
    op = ohlc.loc[day, 'Open']
    upper, lower = op + 0.5 * rng, op - 0.5 * rng
    hit_up = ohlc.loc[day, 'High'] >= upper
    hit_dn = ohlc.loc[day, 'Low'] <= lower
    if not (hit_up or hit_dn):
        continue
    cl = ohlc.loc[day, 'Close']
    if hit_up and hit_dn:
        n_both += 1
        side = 'long' if cl > op else 'short'
    elif hit_up:
        side = 'long'
    else:
        side = 'short'
    if side == 'long':
        r = cl / upper - 1
        n_long += 1
    else:
        r = lower / cl - 1
        n_short += 1
    strat.loc[day] = r - 0.0010  # 10bps round trip
    legs += 1

strat = strat.loc['2006-01-03':'2026-11-13'].dropna()
print('triggers:', legs, '| long:', n_long, '| short:', n_short, '| both-hit:', n_both,
      '| trigger rate:', round(legs / len(strat), 3))
print('strat daily n:', len(strat), strat.index.min().date(), '->', strat.index.max().date())
out = report('r20-dual-thrust', strat, strat, 252, spy_px, spy_ret.loc[strat.index], legs,
             '2006-01->2026-11')
out['n_long'] = int(n_long)
out['n_short'] = int(n_short)
out['n_both'] = int(n_both)
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open('results_dual_thrust.json', 'w'), indent=2, ensure_ascii=False)
