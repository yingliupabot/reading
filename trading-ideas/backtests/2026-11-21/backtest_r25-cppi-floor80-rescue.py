"""r25-cppi-floor80-rescue — CPPI 90% floor x5 multiplier, SPY/SHY, daily (PRE_REGISTER §3b).
Annual January reset: F = 0.80 * V at first trading day close of each year;
within year F grows at SHY rate. E_t = clip(5*(V_t - F_t), 0, V_t),
rebalanced daily at close. Cost 5bps on |dE| (dollars, V0=1).
Window 2006-01-03 -> 2026-11-20. legs = days with |dE|>0.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
from lib import report, load_daily, fmt

spy = load_daily('SPY')
shy = load_daily('SHY')
cal = spy.index.intersection(shy.index)
spy = spy.loc[cal]; shy = shy.loc[cal]
r_spy = spy.pct_change()
r_shy = shy.pct_change()

V = 1.0
F = 0.80
E = 1.00  # 5*(1-0.80) at inception (floor-80% rescue; base script's 0.50 was a floor-90% leftover, fixed 2026-11-21)
rets = [-0.0005 * E]  # day 0: initial purchase cost only
turnovers = [E]
vals, floors, exps = [1.0], [F], [E]
cash_lock_days = 0
jan_resets = [cal[0]]
prev_year = cal[0].year

for i, d in enumerate(cal):
    if i == 0:
        continue
    V_prev = V
    # value evolves with yesterday's exposure
    V = E * (1 + r_spy.loc[d]) + (V - E) * (1 + r_shy.loc[d])
    # floor grows at SHY rate
    F = F * (1 + r_shy.loc[d])
    # January reset on first trading day of a new calendar year
    if d.year != prev_year:
        F = 0.80 * V
        jan_resets.append(d)
        prev_year = d.year
    E_new = min(max(5 * (V - F), 0.0), V)
    cost = abs(E_new - E) * 0.0005
    V = V - cost
    r_day = V / V_prev - 1
    if E_new == 0.0 and V <= F:
        cash_lock_days += 1
    E = E_new
    rets.append(r_day)
    turnovers.append(abs(E_new - exps[-1]))
    vals.append(V); floors.append(F); exps.append(E)

strat = pd.Series(rets, index=cal)
legs = int(sum(1 for t in turnovers if t > 1e-12))
print('jan resets:', len(jan_resets))
print('cash-lock days (E=0 & V<=F):', cash_lock_days)
print('final V:', round(float(vals[-1]), 4), '| max E:', round(float(max(exps)), 3),
      '| mean E:', round(float(np.mean(exps)), 3))
print('legs (|dE|>0 days):', legs)

spy_d = spy.pct_change().loc[strat.index]
out = report('r25-cppi-floor80-rescue', strat, strat, 252, spy, spy_d, legs, '2006-01-03->2026-11-20')
out['cash_lock_days'] = cash_lock_days
out['final_value'] = round(float(vals[-1]), 4)
json.dump(out, open('results_r25-cppi-floor80-rescue.json', 'w'), indent=1)
for sec in ('screen', 'holdout', 'bear', 'full'):
    print(sec, {k: fmt(v) for k, v in out[sec].items()})
print('compliant:', out['compliant'], 'blocked:', out['blocked'])
