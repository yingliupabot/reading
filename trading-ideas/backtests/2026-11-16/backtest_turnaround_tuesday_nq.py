"""r20-turnaround-tuesday-nq — Turnaround Tuesday (Larry Williams; SPY proxy for ES).
Spec: PRE_REGISTER.md §3c. Monday close < prev trading day close -> buy Monday close,
sell Tuesday close (next trading day if Tue holiday); stop 2xATR(14) below entry,
checked on the exit day (daily-bar approximation, exit at stop price).
Cash days earn BIL (library convention). Costs 5bps each way.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
from lib import report

ohlc = pd.read_csv('QQQ_ohlc.csv', index_col=0, parse_dates=True)
cal = ohlc.index
spy_px = pd.read_csv('SPY_daily.csv', index_col=0, parse_dates=True)['Adj Close']  # benchmark is ALWAYS SPY
spy_ret = spy_px.pct_change()
bil = pd.read_csv('BIL_daily.csv', index_col=0, parse_dates=True)['Adj Close']
bil_ret = bil.pct_change().reindex(cal).fillna(0.0)

# Wilder ATR(14) on unadjusted OHLC
prev_close = ohlc['Close'].shift(1)
tr = pd.concat([ohlc['High'] - ohlc['Low'],
                (ohlc['High'] - prev_close).abs(),
                (ohlc['Low'] - prev_close).abs()], axis=1).max(axis=1)
tr_s = tr.dropna()  # index starts cal[1]
atr = pd.Series(index=tr_s.index, dtype=float)
atr.iloc[13] = tr_s.iloc[:14].mean()  # ATR at cal[14]
for j in range(14, len(tr_s)):
    atr.iloc[j] = (atr.iloc[j - 1] * 13 + tr_s.iloc[j]) / 14

strat = bil_ret.copy()
legs = 0
n_stop = 0
mondays = cal[cal.weekday == 0]
for m in mondays:
    i = cal.get_loc(m)
    if i == 0 or pd.isna(atr.get(m)):
        continue
    prev = cal[i - 1]
    if not (ohlc.loc[m, 'Close'] < ohlc.loc[prev, 'Close']):
        continue
    if i + 1 >= len(cal):
        continue
    ex = cal[i + 1]  # Tuesday close (Wednesday if Tue holiday)
    entry = ohlc.loc[m, 'Close']
    stop_px = entry - 2 * atr.loc[m]
    if ohlc.loc[ex, 'Low'] <= stop_px:
        px_exit = stop_px
        n_stop += 1
    else:
        px_exit = ohlc.loc[ex, 'Close']
    strat.loc[m] -= 0.0005  # entry cost
    strat.loc[ex] = (px_exit / entry - 1) - 0.0005  # exit day return minus exit cost
    legs += 1

strat = strat.loc['2006-01-03':'2026-11-13'].dropna()
print('monday entries:', legs, '| stopped:', n_stop)
print('strat daily n:', len(strat), strat.index.min().date(), '->', strat.index.max().date())
out = report('r20-turnaround-tuesday-nq', strat, strat, 252, spy_px, spy_ret.loc[strat.index], legs,
             '2006-01->2026-11')
out['stopped_trades'] = int(n_stop)
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open('results_turnaround_tuesday_nq.json', 'w'), indent=2, ensure_ascii=False)
