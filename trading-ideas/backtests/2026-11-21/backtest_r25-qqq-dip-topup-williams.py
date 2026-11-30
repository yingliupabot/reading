"""r25-qqq-dip-topup-williams — QQQ core + 2x top-up on Williams %R(2)<-90
(PRE_REGISTER §3c). Signal at close; enter next open at 2x; exit at close of
first day with Close > prior day High (held 2x through that close).
Borrow cost on top-up days: BIL daily return + 0.015/252 (T-bill+1.5pp).
Trade cost 5bps/side on the 1x notional at each entry/exit.
Window 2013-01-09 -> 2026-11-20. legs = top-up episodes (pre-counted 267).
Steady-leverage diagnostic: 1.2495x QQQ daily, same borrow cost, no trade costs.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
from lib import report, load_daily, fmt

q = pd.read_csv('QQQ_ohlc.csv', index_col=0, parse_dates=True)
h, l, c, o = q['High'], q['Low'], q['Close'], q['Open']
hh = h.rolling(2).max(); ll = l.rolling(2).min()
wr = (hh - c) / (hh - ll) * (-100)
sig = (wr < -90)

bil = load_daily('BIL')
r_qqq = c.pct_change()
r_bil = bil.pct_change()

idx = q.index
lev = pd.Series(1.0, index=idx)
active = False
episodes = 0
entries, exits = [], []
for k in range(1, len(idx)):
    d, prev = idx[k], idx[k - 1]
    if not active and bool(sig.loc[prev]):
        active = True
        episodes += 1
        entries.append(d)
    if active:
        lev.loc[d] = 2.0
        if c.loc[d] > h.loc[prev]:
            active = False
            exits.append(d)
# if still active at end, it just stays 2x to the end
print('episodes:', episodes, '| entries:', len(entries), '| exits:', len(exits))
print('days at 2x:', int((lev == 2.0).sum()), '| frac:', round(float((lev == 2.0).mean()), 4))

borrow = (r_bil + 0.015 / 252).fillna(0.0)
strat = lev * r_qqq - (lev - 1.0) * borrow
# trade costs: 5bps on 1x notional at each entry (buy) and exit (sell)
for d in entries:
    strat.loc[d] -= 0.0005
for d in exits:
    strat.loc[d] -= 0.0005
strat = strat.loc['2013-01-09':'2026-11-20'].dropna()
print('strat range:', strat.index.min().date(), '->', strat.index.max().date(),
      '| n:', len(strat))

# steady leverage diagnostic (article pass-rule comparator)
E = float((lev.loc[strat.index] == 2.0).mean())
steady = (1 + E) * r_qqq - E * borrow
steady = steady.loc[strat.index].dropna()
print('steady leverage E =', round(E, 4))

spy = load_daily('SPY')
spy_d = spy.pct_change().loc[strat.index]
out = report('r25-qqq-dip-topup-williams', strat, strat, 252, spy, spy_d,
             episodes, '2013-01-09->2026-11-20')
out['episodes'] = episodes
out['frac_days_2x'] = round(float((lev.loc[strat.index] == 2.0).mean()), 4)
out['steady_lev'] = {'sharpe_full': fmt(__import__('lib').sharpe(steady, 252)),
                     'cum': fmt(__import__('lib').cumret(steady)),
                     'maxdd': fmt(__import__('lib').maxdd(steady))}
out['qqq_only'] = {'sharpe_full': fmt(__import__('lib').sharpe(r_qqq.loc[strat.index], 252)),
                   'cum': fmt(__import__('lib').cumret(r_qqq.loc[strat.index])),
                   'maxdd': fmt(__import__('lib').maxdd(r_qqq.loc[strat.index]))}
json.dump(out, open('results_r25-qqq-dip-topup-williams.json', 'w'), indent=1)
for sec in ('screen', 'holdout', 'bear', 'full'):
    print(sec, {k: fmt(v) for k, v in out[sec].items()})
print('steady:', out['steady_lev'], '| qqq only:', out['qqq_only'])
print('compliant:', out['compliant'], 'blocked:', out['blocked'])
