"""r13-p3a-sol-1h: P3A Completed Trend Long v3 (TradingView) on SOLUSDT 1h.
Daily filter: prior completed daily close > daily EMA(20).
Chart filters: open > EMA(100); open > EMA(20) and EMA(20) rising.
Trigger: confirmed bullish candle (close > open) crossing up through the UT-style
ATR(14)x2 trailing line (standard UT Bot stop).
Entry: next bar open. SL = signal close - 2.5*ATR(14); TP = signal close + 5*ATR(14),
frozen at entry. SL/TP checked on bar high/low; both hit in one bar -> SL first.
No pyramiding, no time stop. Optional ADX/volume/session filters OFF.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
import lib

df = pd.read_pickle('sol1h.pkl').sort_values('dt').reset_index(drop=True)
o = df['open'].astype(float).values
h = df['high'].astype(float).values
l = df['low'].astype(float).values
c = df['close'].astype(float).values
ts = pd.DatetimeIndex(df['dt'])
print('bars:', len(df), ts[0], '->', ts[-1], flush=True)

def ema_sma_seed(vals, period):
    out = np.full(len(vals), np.nan)
    if len(vals) < period:
        return out
    k = 2.0 / (period + 1)
    e = vals[:period].mean()
    out[period - 1] = e
    for i in range(period, len(vals)):
        e = vals[i] * k + e * (1 - k)
        out[i] = e
    return out

def wilder_atr(high, low, close, period=14):
    tr = np.full(len(close), np.nan)
    tr[0] = high[0] - low[0]
    for i in range(1, len(close)):
        tr[i] = max(high[i] - low[i], abs(high[i] - close[i - 1]), abs(low[i] - close[i - 1]))
    out = np.full(len(close), np.nan)
    out[period - 1] = np.nanmean(tr[:period])
    for i in range(period, len(close)):
        out[i] = (out[i - 1] * (period - 1) + tr[i]) / period
    return out

ema20 = ema_sma_seed(c, 20)
ema100 = ema_sma_seed(c, 100)
atr = wilder_atr(h, l, c, 14)

# UT Bot trailing stop (nLoss = 2*ATR)
nloss = 2.0 * atr
trail = np.full(len(c), np.nan)
pos_ut = np.zeros(len(c), dtype=int)
prev_trail = 0.0
prev_pos = 0
for i in range(len(c)):
    if np.isnan(nloss[i]):
        continue
    if i == 0 or prev_trail == 0.0:
        t = c[i] - nloss[i]
    elif c[i] > prev_trail:
        t = max(prev_trail, c[i] - nloss[i])
    else:
        t = min(prev_trail, c[i] + nloss[i])
    trail[i] = t
    if c[i] < t:
        p = -1
    elif c[i] > t:
        p = 1
    else:
        p = prev_pos
    pos_ut[i] = p
    prev_trail = t
    prev_pos = p

# daily filter: prior completed UTC-day close vs daily EMA(20)
daily_close = pd.Series(c, index=ts).resample('D').last()
daily_ema20 = ema_sma_seed(daily_close.values, 20)
daily_ema20_s = pd.Series(daily_ema20, index=daily_close.index)
# for each 1h bar, prior completed day = the UTC date before the bar's date
bar_date = ts.normalize()
prev_day_close = daily_close.shift(1).reindex(bar_date).values
prev_day_ema = daily_ema20_s.shift(1).reindex(bar_date).values
daily_ok = (~np.isnan(prev_day_close)) & (~np.isnan(prev_day_ema)) & (prev_day_close > prev_day_ema)

trades = []
position = None  # (entry_bar_idx, entry_px, sl, tp, signal_bar)
for i in range(101, len(c) - 1):
    if position is not None:
        entry_bar, entry_px, sl, tp, sig_bar = position
        # exit checks on bar i (from entry bar onward)
        hit_sl = l[i] <= sl
        hit_tp = h[i] >= tp
        if hit_sl or hit_tp:
            exit_px = sl if hit_sl else tp
            reason = 'stop_loss' if hit_sl else 'take_profit'
            trades.append({'entry_bar': entry_bar, 'exit_bar': i,
                           'entry_px': entry_px, 'exit_px': exit_px, 'reason': reason})
            position = None
        continue
    # entry signal at bar i close; execute at bar i+1 open
    if np.isnan(ema20[i]) or np.isnan(ema100[i]) or np.isnan(atr[i]):
        continue
    cross_up = pos_ut[i] == 1 and pos_ut[i - 1] != 1
    bullish = c[i] > o[i]
    if not (cross_up and bullish):
        continue
    if not (o[i] > ema20[i] and ema20[i] > ema20[i - 1] and o[i] > ema100[i]):
        continue
    if not daily_ok[i]:
        continue
    sl = c[i] - 2.5 * atr[i]
    tp = c[i] + 5.0 * atr[i]
    position = (i + 1, o[i + 1], sl, tp, i)
# open position at end: close at last bar close (mark to market, count as trade)
if position is not None:
    entry_bar, entry_px, sl, tp, sig_bar = position
    trades.append({'entry_bar': entry_bar, 'exit_bar': len(c) - 1,
                   'entry_px': entry_px, 'exit_px': c[-1], 'reason': 'open_at_end'})

print('trades:', len(trades))
from collections import Counter
print(Counter(t['reason'] for t in trades))
rets = np.array([t['exit_px'] / t['entry_px'] - 1.0 - 2 * lib.COST for t in trades])
print('mean trade ret: %.4f  win rate: %.3f  total: %.4f' % (
    rets.mean(), (rets > 0).mean(), (1 + rets).prod() - 1))
json.dump({'n_trades': len(trades),
           'reasons': dict(Counter(t['reason'] for t in trades)),
           'mean_ret': float(rets.mean()), 'win_rate': float((rets > 0).mean()),
           'total_ret': float((1 + rets).prod() - 1)},
          open('results_sol_trades.json', 'w'), indent=1)

strat_daily = pd.Series(0.0, index=pd.date_range(ts[0].date(), ts[-1].date(), freq='D', tz='UTC'))
for t, r in zip(trades, rets):
    d = pd.Timestamp(ts[t['exit_bar']].date(), tz='UTC')
    strat_daily.loc[d] += float(r)
strat_daily.index = strat_daily.index.tz_convert(None)
spy_px = pd.read_pickle('panel_close.pkl')['SPY'].dropna()
spy_ret_d = spy_px.pct_change()
spy_px_s = spy_px.loc[strat_daily.index[0]:strat_daily.index[-1]]
spy_ret_s = spy_ret_d.loc[strat_daily.index[0]:strat_daily.index[-1]]
rep = lib.report('r13-p3a-sol-1h', strat_daily, strat_daily, 365, spy_px_s,
                 spy_ret_s, len(trades) * 2, '2020-08->2026-10 1h bars, daily P&L',
                 strat_freq=365, spy_freq=252)
print(json.dumps(rep, indent=1, default=str))
json.dump(rep, open('results_sol.json', 'w'), indent=1, default=str)
