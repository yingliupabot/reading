"""Independent recheck of r82 (fresh implementation, not a copy of backtest_r82.py).

Re-derives the strategy from the QC code rules in PRE_REGISTER_r82.md with a
different code path: vectorised rolling vol, explicit ROC matrix, state machine
as a separate pass. Compares headline numbers against results_r82.json.
"""
import json
import math
import pandas as pd
import numpy as np

W = '_work/'

# independent price load (same Yahoo source, fresh read of the CSVs)
tickers = ['SPY', 'QQQ', 'TLT', 'TLH', 'GLD', 'SLV', 'XLU', 'XLI', 'DBB', 'UUP']
px = pd.DataFrame({t: pd.read_csv(W + f'{t}_r82.csv', index_col=0, parse_dates=True).iloc[:, 0]
                   for t in tickers})
px.index = pd.to_datetime(px.index)
px = px.loc['2008-01-01':'2026-11-30']
assert not px.isna().any().any()

# rolling 126d annualised vol of SPY (ddof=1, sqrt(252)) — vectorised
spy_dret = px['SPY'].pct_change()
sigma = spy_dret.rolling(126).std(ddof=1) * math.sqrt(252)
lookback = ((1.0 - sigma) * 85).fillna(0).astype(int)
settling = (sigma * 85).fillna(0).astype(int)

# ROC matrix for the six signal tickers: pct change over lookback days.
# Signals on day t must use closes through t-1 only (no lookahead):
# the value indexed at i is computed from closes ending at i-1.
sig = ['GLD', 'SLV', 'XLU', 'XLI', 'UUP', 'DBB']
roc = pd.DataFrame(index=px.index, columns=sig, dtype=float)
closes = px[sig]
for i, d in enumerate(px.index):
    if i < 1:
        continue
    lb = int(lookback.iloc[i - 1])  # lookback from sigma through t-1
    if lb < 1 or i - 1 - lb < 0:
        continue
    roc.iloc[i] = closes.iloc[i - 1] / closes.iloc[i - 1 - lb] - 1.0
suspected = (roc['GLD'] > roc['SLV']) & (roc['XLU'] > roc['XLI']) & (roc['UUP'] > roc['DBB'])
suspected = suspected.fillna(False)
# settling likewise from data through t-1
settling = settling.shift(1).fillna(0).astype(int)

# state machine from first signal day (2008-12-16)
first = pd.Timestamp('2008-12-16')
bull = True
last = 0
day = 0
states = pd.Series(np.nan, index=px.index, dtype=object)
switches = 0
prev = None
for d in px.index:
    if d < first:
        continue
    if suspected.loc[d]:
        bull = False
        last = day
    if day >= last + int(settling.loc[d]):
        bull = True
    day += 1
    states.loc[d] = bull
    if prev is not None and bull != prev:
        switches += 1
    prev = bull

# daily returns: position set by state of day t, close-to-close
bull_ret = 0.495 * px['SPY'].pct_change() + 0.495 * px['QQQ'].pct_change()
bear_ret = 0.495 * px['TLT'].pct_change() + 0.495 * px['TLH'].pct_change()
strat = pd.Series(0.0, index=px.index)
for d in px.index:
    if pd.isna(states.loc[d]):
        continue
    strat.loc[d] = bull_ret.loc[d] if states.loc[d] else bear_ret.loc[d]
# costs: first entry 5bp, each switch 10bp
strat.loc[first] -= 0.0005
# switch dates
sw_dates = []
prev = None
for d in px.index:
    if pd.isna(states.loc[d]):
        continue
    if prev is not None and states.loc[d] != prev:
        sw_dates.append(d)
        strat.loc[d] -= 0.0010
    prev = states.loc[d]
spy = spy_dret.fillna(0.0)
strat = strat.fillna(0.0)

def sharpe(s):
    return float(s.mean() / s.std(ddof=1) * math.sqrt(252))

N = len(px)
k = math.ceil(0.8 * N)
sel = slice(px.index[0], px.index[k - 1])
hold = slice(px.index[k], px.index[-1])
runmax = px['SPY'].cummax()
bear = (px['SPY'] / runmax - 1) <= -0.20

out = {
    'selection_strategy_sharpe': sharpe(strat.loc[sel]),
    'selection_spy_sharpe': sharpe(spy.loc[sel]),
    'holdout_strategy_sharpe': sharpe(strat.loc[hold]),
    'holdout_spy_sharpe': sharpe(spy.loc[hold]),
    'bear_strategy_sharpe': sharpe(strat[bear]),
    'bear_spy_sharpe': sharpe(spy[bear]),
    'full_strategy_sharpe': sharpe(strat),
    'full_spy_sharpe': sharpe(spy),
    'switches': switches,
    'legs': switches * 4 + 2,
    'full_cumret': float((1 + strat).prod() - 1),
}
main = json.load(open(W + 'results_r82.json'))
print(json.dumps(out, indent=2))
print('--- comparison vs backtest_r82.py ---')
pairs = [
    ('selection_strategy_sharpe', out['selection_strategy_sharpe'], main['selection']['strategy_sharpe']),
    ('selection_spy_sharpe', out['selection_spy_sharpe'], main['selection']['spy_sharpe']),
    ('holdout_strategy_sharpe', out['holdout_strategy_sharpe'], main['holdout']['strategy_sharpe']),
    ('holdout_spy_sharpe', out['holdout_spy_sharpe'], main['holdout']['spy_sharpe']),
    ('bear_strategy_sharpe', out['bear_strategy_sharpe'], main['bear_segment']['strategy_sharpe']),
    ('bear_spy_sharpe', out['bear_spy_sharpe'], main['bear_segment']['spy_sharpe']),
    ('full_strategy_sharpe', out['full_strategy_sharpe'], main['full']['strategy_sharpe']),
    ('full_cumret', out['full_cumret'], main['full']['strategy_cumret']),
]
ok = True
for name, a, b in pairs:
    d = abs(a - b)
    flag = 'OK' if d < 1e-9 else 'MISMATCH'
    if d >= 1e-9:
        ok = False
    print(f'{name}: recheck {a:.6f} vs main {b:.6f} diff {d:.2e} {flag}')
print('switches:', out['switches'], 'vs', main['switches'], '| legs:', out['legs'], 'vs', main['legs_traded'])
print('RECHECK', 'PASS' if ok and out['switches'] == main['switches'] else 'FAIL')
json.dump(out, open(W + 'recheck_r82.json', 'w'), indent=2)
