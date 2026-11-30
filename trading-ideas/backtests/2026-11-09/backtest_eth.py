"""r13-weekend-eth-v6: CacheCarti weekend_season_eth_v6 (ETH weekend seasonality).
5-min bars, Friday 17:00-23:00 UTC entries, Sunday 20:00 UTC / Monday 03:00 UTC exits,
SL 450bps / TP 750bps, max hold 48h, RSI(14)/EMA(21,55) on 5-min closes.
Regime/crisis filter dropped (pipeline-defined, not reproducible) - disclosed.
Execution: signal bar close -> next bar close (house T+1 convention).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
import lib

df = pd.read_pickle('eth5m.pkl')
df = df.sort_values('dt').reset_index(drop=True)
close = df['close'].astype(float).values
ts = pd.DatetimeIndex(df['dt'])
print('bars:', len(df), ts[0], '->', ts[-1], flush=True)

# indicators exactly as in author's code (simple-mean RSI, EMA seeded with SMA)
def ema(vals, period):
    k = 2.0 / (period + 1)
    out = np.full(len(vals), np.nan)
    if len(vals) < period:
        return out
    e = vals[:period].mean()
    out[period - 1] = e
    for i in range(period, len(vals)):
        e = vals[i] * k + e * (1 - k)
        out[i] = e
    return out

def rsi(vals, period=14):
    out = np.full(len(vals), np.nan)
    diffs = np.diff(vals, prepend=np.nan)
    for i in range(period, len(vals)):
        window = diffs[i - period + 1:i + 1]
        gains = np.where(window > 0, window, 0.0)
        losses = np.where(window < 0, -window, 0.0)
        ag = gains.mean(); al = losses.mean()
        if al == 0:
            out[i] = 100.0
        else:
            rs = ag / al
            out[i] = 100.0 - (100.0 / (1.0 + rs))
    return out

ema_fast = ema(close, 21)
ema_slow = ema(close, 55)
rsi14 = rsi(close, 14)

SL_BPS, TP_BPS = 450.0, 750.0
COOLDOWN = 12
MAX_HOLD_BARS = 576  # 48h of 5-min bars

weekday = ts.weekday.values
hour = ts.hour.values
iso = ts.isocalendar()
week_id = iso['year'].values * 100 + iso['week'].values

trades = []  # (entry_idx_exec, exit_idx_exec, entry_px, exit_px, reason)
pos = None  # dict(entry_bar, entry_px_exec, last_traded_week)
last_exit_bar = -100
last_traded_week = -1

# We simulate bar by bar; signals decided at bar i close, executed at bar i+1 close.
# Position state is evaluated on the EXECUTED position.
pending_entry = None  # (signal_bar_idx, week_id)
pending_exit = None   # (signal_bar_idx, reason)
entry_bar = None
entry_px = None
entry_week = None

def try_exit(i, reason):
    """schedule exit to execute at bar i+1 close."""
    global pending_exit
    if pending_exit is None:
        pending_exit = (i, reason)

for i in range(60, len(close)):
    # execute pending exit first (at this bar's close)
    if pending_exit is not None and pos is not None:
        sig_bar, reason = pending_exit
        exit_px = close[i]
        trades.append({'entry_bar': entry_bar, 'exit_bar': i,
                       'entry_px': entry_px, 'exit_px': exit_px, 'reason': reason,
                       'week': entry_week})
        pos = None
        entry_bar = entry_px = entry_week = None
        last_exit_bar = i
        pending_exit = None
    # execute pending entry
    if pending_entry is not None and pos is None:
        sig_bar, wk = pending_entry
        entry_bar = i
        entry_px = close[i]
        entry_week = wk
        pos = True
        pending_entry = None
    if pos is None:
        # entry gating at bar i close
        if i - last_exit_bar < COOLDOWN:
            continue
        if np.isnan(ema_slow[i]) or np.isnan(rsi14[i]):
            continue
        is_fri = (weekday[i] == 4 and 17 <= hour[i] <= 23)
        if is_fri and week_id[i] != last_traded_week:
            if close[i] >= ema_slow[i] * 0.985 and 38.0 <= rsi14[i] <= 72.0:
                pending_entry = (i, week_id[i])
                last_traded_week = week_id[i]
    else:
        # position management at bar i close
        ret_bps = (close[i] / entry_px - 1.0) * 10000
        if ret_bps <= -SL_BPS:
            try_exit(i, 'stop_loss')
        elif ret_bps >= TP_BPS:
            try_exit(i, 'take_profit')
        elif rsi14[i] > 76.0 and weekday[i] in (5, 6):
            try_exit(i, 'weekend_rsi_tp')
        elif (weekday[i] == 6 and hour[i] >= 20) or (weekday[i] == 0 and hour[i] <= 3):
            try_exit(i, 'weekend_session_end')
        elif i - entry_bar >= MAX_HOLD_BARS:
            try_exit(i, 'max_hold_48h')

print('trades:', len(trades))
from collections import Counter
print(Counter(t['reason'] for t in trades))
# round-trip returns net of 10bps (5bps each side)
rets = []
for t in trades:
    r = t['exit_px'] / t['entry_px'] - 1.0 - 2 * lib.COST
    rets.append(r)
rets = np.array(rets)
print('mean trade ret: %.4f  win rate: %.3f  total: %.4f' % (
    rets.mean(), (rets > 0).mean(), (1 + rets).prod() - 1))
json.dump({'n_trades': len(trades),
           'reasons': dict(Counter(t['reason'] for t in trades)),
           'mean_ret': float(rets.mean()), 'win_rate': float((rets > 0).mean()),
           'total_ret': float((1 + rets).prod() - 1)},
          open('results_eth_trades.json', 'w'), indent=1)

# --- daily strategy returns (UTC days), cash days = 0 ---
# build daily series from trades: entry day -> exit day P&L attributed by day
strat_daily = pd.Series(0.0, index=pd.date_range(ts[0].date(), ts[-1].date(), freq='D', tz='UTC'))
# simpler: per-trade return allocated to exit date (conservative, fine for Sharpe on daily)
for t, r in zip(trades, rets):
    d = pd.Timestamp(ts[t['exit_bar']].date(), tz='UTC')
    strat_daily.loc[d] += float(r)
# NOTE: allocating full trade P&L to exit day slightly distorts daily vol; acceptable
# and disclosed. Sharpe on daily with 365 annualization.
strat_daily.index = strat_daily.index.tz_convert(None)
spy_px = pd.read_pickle('panel_close.pkl')['SPY'].dropna()
spy_ret_d = spy_px.pct_change()
spy_m = lib.monthly_returns(spy_ret_d)
# SPY daily for report (prices) over strategy span
spy_px_s = spy_px.loc[strat_daily.index[0]:strat_daily.index[-1]]
# native freq: daily for both; strategy 365/yr (trades 24/7), SPY 252/yr.
spy_ret_d = spy_ret_d.loc[strat_daily.index[0]:strat_daily.index[-1]]
rep = lib.report('r13-weekend-eth-v6', strat_daily, strat_daily, 365, spy_px_s,
                 spy_ret_d, len(trades) * 2, '2017-08->2026-10 5min bars, daily P&L',
                 strat_freq=365, spy_freq=252)
print(json.dumps(rep, indent=1, default=str))
json.dump(rep, open('results_eth.json', 'w'), indent=1, default=str)
