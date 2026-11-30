"""r25-gap-go-daily-08pct-rescue — SPY gap continuation, daily (PRE_REGISTER §3a).
gap = (Open - PrevClose)/PrevClose; |gap|>=0.4% -> trade open->close in gap
direction; flat otherwise. Cost 5bps/side (0.001 per round trip).
Window 2006-01-03 -> 2026-11-20. legs = trade days.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
from lib import report, load_daily, fmt

q = pd.read_csv('SPY_ohlc.csv', index_col=0, parse_dates=True)
o, c = q['Open'], q['Close']
prev_close = c.shift(1)
gap = (o - prev_close) / prev_close
day_ret = (c - o) / o
trade = gap.abs() >= 0.008
direction = np.sign(gap)
strat = pd.Series(np.where(trade, direction * day_ret - 0.001, 0.0), index=q.index)
strat = strat.loc['2006-01-03':'2026-11-20']
legs = int(trade.loc[strat.index].sum())
print('trade days:', legs, '| long days:', int(((trade) & (direction > 0)).loc[strat.index].sum()),
      '| short days:', int(((trade) & (direction < 0)).loc[strat.index].sum()))
print('gap-day stats: mean gap on trade days:',
      round(float(gap[trade].mean()), 4), '| day_ret on long days:',
      round(float(day_ret[(trade) & (direction > 0)].mean()), 5),
      '| day_ret on short days:',
      round(float(day_ret[(trade) & (direction < 0)].mean()), 5))

spy = load_daily('SPY').pct_change().loc[strat.index]
spy_native = spy  # daily
out = report('r25-gap-go-daily-08pct-rescue', strat, strat, 252, load_daily('SPY'), spy_native,
             legs, '2006-01-03->2026-11-20')
out['gap_threshold'] = 0.008
out['n_trade_days'] = legs
json.dump(out, open('results_r25-gap-go-daily-08pct-rescue.json', 'w'), indent=1)
print(json.dumps({k: (fmt(v) if isinstance(v, float) else v) for k, v in out.items()
                  if k in ('legs', 'compliant', 'blocked')}, indent=1))
for sec in ('screen', 'holdout', 'bear', 'full'):
    print(sec, {k: fmt(v) for k, v in out[sec].items()})
