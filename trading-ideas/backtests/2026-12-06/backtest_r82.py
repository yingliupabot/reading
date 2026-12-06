"""r82 'In and Out' ROC cross-comparison bull/bear switch — backtest per PRE_REGISTER_r82.md.

Rules frozen before running; see PRE_REGISTER_r82.md. Data: Yahoo adjusted closes
downloaded 2026-12-06 (_work/*_r82.csv, 2007-06-01 -> 2026-11-30).
"""
import json
import math
import numpy as np
import pandas as pd

WORK = '_work/'
TICKERS = ['SPY', 'QQQ', 'TLT', 'TLH', 'GLD', 'SLV', 'XLU', 'XLI', 'DBB', 'UUP']
TC = 85            # time_constant (code default; not tuned)
HIST = 126         # HISTORICAL_SAMPLE_SIZE
COST_SWITCH = 0.0010   # 4 legs x 49.5% x 5bp ~ 9.9bp per regime switch
COST_ENTRY = 0.0005    # 2 legs x 49.5% x 5bp on first entry
WARMUP_DAYS = 350

closes = {}
for t in TICKERS:
    s = pd.read_csv(WORK + f'{t}_r82.csv', index_col=0, parse_dates=True).iloc[:, 0]
    s.index = pd.to_datetime(s.index)
    closes[t] = s
px = pd.DataFrame(closes).sort_index()
assert px.isna().sum().sum() == 0, 'NaNs in price panel'
assert (px.index == px['SPY'].dropna().index).all()

# ---- window & warmup (mechanical, fixed before running) ----
win = px.loc['2008-01-01':'2026-11-30']
N = len(win)
warmup_end = pd.Timestamp('2008-01-01') + pd.Timedelta(days=WARMUP_DAYS)  # 2008-12-16
first_signal_day = win.index[win.index >= warmup_end][0]
print(f'window trading days N={N}, warmup end {warmup_end.date()}, first signal day {first_signal_day.date()}')

spy_ret = win['SPY'].pct_change()
rets = pd.DataFrame(index=win.index)

# ---- signal / state machine (code order: two separate ifs) ----
bull = True
last_downturn = 0
day_count = 0
state = {}          # date -> True bull / False bear (position held that day)
switches = []       # (date, from, to)
prev_state = None
for i, date in enumerate(win.index):
    if date < first_signal_day:
        state[date] = None  # cash during warmup
        continue
    # history: closes through t-1 (no lookahead)
    hist = px.loc[:date].iloc[:-1]
    spy_hist = hist['SPY']
    daily = spy_hist.pct_change().iloc[-HIST:]  # last 126 daily returns
    sigma = float(daily.std(ddof=1) * math.sqrt(252))
    lookback = int((1.0 - sigma) * TC)
    settling = int(sigma * TC)
    assert lookback >= 1, f'lookback {lookback} on {date}'
    roc = {}
    for t in ['GLD', 'SLV', 'XLU', 'XLI', 'UUP', 'DBB']:
        c = hist[t]
        roc[t] = c.iloc[-1] / c.iloc[-1 - lookback] - 1.0
    suspected = (roc['GLD'] > roc['SLV'] and roc['XLU'] > roc['XLI']
                 and roc['UUP'] > roc['DBB'])
    if suspected:
        bull = False
        last_downturn = day_count
    if day_count >= last_downturn + settling:
        bull = True
    day_count += 1
    state[date] = bull
    if prev_state is not None and bull != prev_state:
        switches.append((str(date.date()), 'bull' if prev_state else 'bear',
                         'bull' if bull else 'bear'))
    prev_state = bull

# ---- daily strategy returns ----
strat = pd.Series(0.0, index=win.index)
legs = 0
switch_dates = {s[0] for s in switches}
first_entry_done = False
prev = None
for date in win.index:
    st = state[date]
    if st is None:
        continue
    legs_today = 0
    if prev is None:
        legs_today = 2  # initial entry
        first_entry_done = True
    elif st != prev:
        legs_today = 4  # switch: liquidate 2 + buy 2
    legs += legs_today
    holdings = ['SPY', 'QQQ'] if st else ['TLT', 'TLH']
    r = 0.0
    for t in holdings:
        r += 0.495 * win[t].pct_change().loc[date]
    if legs_today == 2:
        r -= COST_ENTRY
    elif legs_today == 4:
        r -= COST_SWITCH
    strat.loc[date] = r
    prev = st

strat = strat.fillna(0.0)
spy = spy_ret.fillna(0.0)

# ---- split 80/20 by trading days (mechanical) ----
k = math.ceil(0.8 * N)
split_date = win.index[k]  # first holdout day
sel = slice(win.index[0], win.index[k - 1])
hold = slice(win.index[k], win.index[-1])
print(f'split: selection {win.index[0].date()}->{win.index[k-1].date()} ({k} days), '
      f'holdout {split_date.date()}->{win.index[-1].date()} ({N-k} days)')

def sharpe(s):
    s = s.dropna()
    return float(s.mean() / s.std(ddof=1) * math.sqrt(252)) if len(s) > 1 and s.std(ddof=1) != 0 else float('nan')

def cumret(s):
    return float((1 + s).prod() - 1)

def maxdd(s):
    eq = (1 + s).cumprod()
    return float((eq / eq.cummax() - 1).min())

# ---- bear segment: SPY drawdown >= 20% ----
runmax = win['SPY'].cummax()
dd = win['SPY'] / runmax - 1
bear_mask = dd <= -0.20
print(f'bear days: {int(bear_mask.sum())} of {N}')

res = {
    'window': ['2008-01-01', '2026-11-30'],
    'trading_days': N,
    'first_signal_day': str(first_signal_day.date()),
    'split_date': str(split_date.date()),
    'selection_days': k,
    'holdout_days': N - k,
    'switches': len(switches),
    'legs_traded': int(legs),
    'bear_days': int(bear_mask.sum()),
    'selection': {
        'strategy_sharpe': sharpe(strat.loc[sel]),
        'spy_sharpe': sharpe(spy.loc[sel]),
        'gate': max(0.6, sharpe(spy.loc[sel]) + 0.2),
        'strategy_cumret': cumret(strat.loc[sel]),
        'spy_cumret': cumret(spy.loc[sel]),
        'strategy_maxdd': maxdd(strat.loc[sel]),
        'spy_maxdd': maxdd(spy.loc[sel]),
    },
    'holdout': {
        'strategy_sharpe': sharpe(strat.loc[hold]),
        'spy_sharpe': sharpe(spy.loc[hold]),
        'gate': max(0.6, sharpe(spy.loc[hold]) + 0.2),
        'strategy_cumret': cumret(strat.loc[hold]),
        'spy_cumret': cumret(spy.loc[hold]),
        'strategy_maxdd': maxdd(strat.loc[hold]),
        'spy_maxdd': maxdd(spy.loc[hold]),
    },
    'bear_segment': {
        'strategy_sharpe': sharpe(strat[bear_mask]),
        'spy_sharpe': sharpe(spy[bear_mask]),
        'strategy_cumret': cumret(strat[bear_mask]),
        'spy_cumret': cumret(spy[bear_mask]),
    },
    'full': {
        'strategy_sharpe': sharpe(strat),
        'spy_sharpe': sharpe(spy),
        'strategy_cumret': cumret(strat),
        'spy_cumret': cumret(spy),
        'strategy_maxdd': maxdd(strat),
        'spy_maxdd': maxdd(spy),
        'strategy_cagr': float((1 + cumret(strat)) ** (252 / N) - 1),
        'spy_cagr': float((1 + cumret(spy)) ** (252 / N) - 1),
    },
}
for seg in ['selection', 'holdout', 'bear_segment', 'full']:
    print(seg, json.dumps(res[seg], indent=1))

strat.to_csv(WORK + 'r82_strategy_daily.csv')
spy.to_csv(WORK + 'r82_spy_daily.csv')
with open(WORK + 'results_r82.json', 'w') as f:
    json.dump(res, f, indent=2)
with open(WORK + 'switches_r82.json', 'w') as f:
    json.dump(switches, f, indent=2)
print('switches:', len(switches), 'legs:', legs)
print('first 10 switches:', switches[:10])
