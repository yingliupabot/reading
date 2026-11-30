"""r13-tom-day1: hold SPY only on the first trading day of each month.
Buy prior close, sell that day's close. Cash otherwise."""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
import lib

spy = lib.load_daily('SPY')
spy = spy.loc['2006-01-01':'2026-10-31']
ret = spy.pct_change()
# first trading day of each month
months = spy.index.to_period('M')
first_days = spy.groupby(months).head(1).index
is_first = spy.index.isin(first_days)
strat = pd.Series(0.0, index=spy.index)
# hold on first day: return of that day minus round-trip cost (buy prev close + sell close)
strat.loc[is_first] = ret.loc[is_first] - 2 * lib.COST
legs = 2 * int(is_first.sum())
print('first days:', int(is_first.sum()), 'legs:', legs)
rep = lib.report('r13-tom-day1', strat, strat, 252, spy,
                 ret, legs, '2006-01->2026-10 daily')
print(json.dumps(rep, indent=1, default=str))
json.dump(rep, open('results_tom.json', 'w'), indent=1, default=str)
