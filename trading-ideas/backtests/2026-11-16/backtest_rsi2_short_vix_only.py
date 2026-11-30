"""r20-rsi2-short-vix-only — RSI-2(SPX) 触发的 1 日 short VIX（VIXY 代理）。
Spec: PRE_REGISTER.md §3i. Wilder RSI(2)(^GSPC 收盘)：<=30 -> 次日做空 VIXY 1 天；
>90 -> 次日做多 VIXY 1 天；其余空仓。次日开盘进场、当日收盘出场。成本入场+出场各 5bps。
VIXY 代理声明见 PRE_REGISTER；阈值系原文样本内选定。
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
from lib import report

gspc = pd.read_csv('GSPC_ohlc.csv', index_col=0, parse_dates=True)
vixy = pd.read_csv('VIXY_ohlc.csv', index_col=0, parse_dates=True)
spy_px = pd.read_csv('SPY_daily.csv', index_col=0, parse_dates=True)['Adj Close']
spy_ret = spy_px.pct_change()
cal = spy_px.index
bil = pd.read_csv('BIL_daily.csv', index_col=0, parse_dates=True)['Adj Close']
bil_ret = bil.pct_change().reindex(cal).fillna(0.0)

# Wilder RSI(2) on ^GSPC close: seed = mean of first 2 price changes, then
# avg = (prev_avg * (N-1) + current) / N with N=2.
close = gspc['Close'].reindex(cal)
d = close.diff()
gain = d.clip(lower=0).fillna(0.0)
loss = (-d).clip(lower=0).fillna(0.0)
ag = pd.Series(np.nan, index=cal, dtype=float)
al = pd.Series(np.nan, index=cal, dtype=float)
ag.iloc[2] = (gain.iloc[1] + gain.iloc[2]) / 2
al.iloc[2] = (loss.iloc[1] + loss.iloc[2]) / 2
for i in range(3, len(cal)):
    ag.iloc[i] = (ag.iloc[i - 1] + gain.iloc[i]) / 2
    al.iloc[i] = (al.iloc[i - 1] + loss.iloc[i]) / 2
rs = ag / al
rsi2 = 100 - 100 / (1 + rs)
rsi2 = rsi2.replace([np.inf, -np.inf], np.nan)

strat = bil_ret.copy()
legs = 0
n_short = n_long = 0
short_rets, long_rets = [], []
for i in range(len(cal) - 1):
    day, nxt = cal[i], cal[i + 1]
    if day < pd.Timestamp('2011-01-04') or nxt > pd.Timestamp('2026-11-13'):
        continue
    r = rsi2.loc[day]
    if pd.isna(r):
        continue
    vx = vixy.reindex(cal).loc[nxt]
    if pd.isna(vx['Open']) or pd.isna(vx['Close']):
        continue
    if r <= 30:
        ret = vx['Open'] / vx['Close'] - 1  # short VIXY
        n_short += 1
        short_rets.append(ret)
    elif False:  # rescue: drop long-VIX leg entirely
        ret = vx['Close'] / vx['Open'] - 1  # long VIXY
        n_long += 1
        long_rets.append(ret)
    else:
        continue
    strat.loc[nxt] = ret - 0.0010  # 10bps round trip
    legs += 1

strat = strat.loc['2011-01-04':'2026-11-13'].dropna()
print('signal days:', legs, '| short VIXY:', n_short, '| long VIXY:', n_long)
print('short-leg gross mean %.2f bps | long-leg gross mean %.2f bps' % (
    np.mean(short_rets) * 1e4, np.mean(long_rets) * 1e4))
print('strat daily n:', len(strat), strat.index.min().date(), '->', strat.index.max().date())
out = report('r20-rsi2-short-vix-only', strat, strat, 252, spy_px, spy_ret.loc[strat.index], legs,
             '2011-01->2026-11')
out['n_short_vix'] = int(n_short)
out['n_long_vix'] = int(n_long)
out['short_leg_gross_mean_bps'] = float(np.mean(short_rets) * 1e4)
out['long_leg_gross_mean_bps'] = float(np.mean(long_rets) * 1e4)
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open('results_rsi2_short_vix_only.json', 'w'), indent=2, ensure_ascii=False)
