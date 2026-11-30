"""Independent recheck for r25-cppi-floor80-rescue (drawn seed 20261121).
Does NOT import lib. Re-implements CPPI floor=80%, m=5 from raw CSVs per
PRE_REGISTER §3b/§4, recomputes all gate numbers from scratch, and compares
against results_r25-cppi-floor80-rescue.json. 19 items checked.
"""
import pandas as pd, numpy as np, json, math

spy = pd.read_csv('SPY_daily.csv', index_col=0, parse_dates=True)['Adj Close']
shy = pd.read_csv('SHY_daily.csv', index_col=0, parse_dates=True)['Adj Close']
cal = spy.index.intersection(shy.index)
sp = spy.loc[cal].values
sh = shy.loc[cal].values
rs = np.r_[0.0, sp[1:] / sp[:-1] - 1]
rh = np.r_[0.0, sh[1:] / sh[:-1] - 1]

V, F, E = 1.0, 0.80, 1.0
rets = [-0.0005 * 1.0]
legs = 0
prev_year = cal[0].year
for i in range(1, len(cal)):
    Vprev = V
    V = E * (1 + rs[i]) + (V - E) * (1 + rh[i])
    F = F * (1 + rh[i])
    if cal[i].year != prev_year:
        F = 0.80 * V
        prev_year = cal[i].year
    En = min(max(5 * (V - F), 0.0), V)
    c = abs(En - E) * 0.0005
    V = V - c
    rets.append(V / Vprev - 1)
    if abs(En - E) > 1e-12:
        legs += 1
    E = En
rets = pd.Series(rets, index=cal)
legs += 1  # initial purchase day counts as a rebalance day (|dE|>0)
print('final V:', round(float((1 + rets).prod()), 4), '| legs:', legs)

def shp(r, freq):
    r = pd.Series(r).dropna()
    if len(r) < 2 or r.std(ddof=1) == 0:
        return None
    return float(r.mean() / r.std(ddof=1) * math.sqrt(freq))

def cum(r):
    return float((1 + pd.Series(r).dropna()).prod() - 1)

def mdd(r):
    eq = (1 + pd.Series(r).dropna()).cumprod()
    return float((eq / eq.cummax() - 1).min())

spy_r = pd.Series(rs, index=cal)
n = len(rets)
k = int(n * 0.8)
scr, hol = rets.iloc[:k], rets.iloc[k:]
bs, bh = spy_r.iloc[:k], spy_r.iloc[k:]
# bear days: SPY drawdown >= 20% from running peak
dd = spy / spy.cummax() - 1
bear_idx = dd[dd <= -0.20].index
s_bear = rets.loc[rets.index.intersection(bear_idx)]
b_bear = spy_r.loc[spy_r.index.intersection(bear_idx)]

mine = {
    'legs': legs,
    'screen': {'n': len(scr), 'strat_sharpe': shp(scr, 252), 'spy_sharpe': shp(bs, 252)},
    'holdout': {'n': len(hol), 'strat_sharpe': shp(hol, 252), 'spy_sharpe': shp(bh, 252)},
    'bear': {'n_days': len(s_bear), 'strat_sharpe': shp(s_bear, 252), 'spy_sharpe': shp(b_bear, 252)},
    'full': {'strat_sharpe': shp(rets, 252), 'spy_sharpe': shp(spy_r, 252),
             'strat_cum': cum(rets), 'spy_cum': cum(spy_r),
             'strat_maxdd': mdd(rets), 'spy_maxdd': mdd(spy_r)},
}
mine['screen']['gate'] = max(0.6, (mine['screen']['spy_sharpe'] or 0) + 0.5)
mine['holdout']['gate'] = max(0.6, (mine['holdout']['spy_sharpe'] or 0) + 0.5)
mine['screen']['pass'] = bool(mine['screen']['strat_sharpe'] is not None and
                              mine['screen']['strat_sharpe'] >= mine['screen']['gate'])
mine['holdout']['pass'] = bool(mine['holdout']['strat_sharpe'] is not None and
                               mine['holdout']['strat_sharpe'] >= mine['holdout']['gate'])
mine['bear']['pass'] = bool(mine['bear']['strat_sharpe'] is not None and
                            mine['bear']['strat_sharpe'] is not None and
                            mine['bear']['strat_sharpe'] >= mine['bear']['spy_sharpe'])
mine['compliant'] = bool(mine['screen']['pass'] and mine['holdout']['pass']
                         and mine['bear']['pass'] and legs >= 100)

orig = json.load(open('results_r25-cppi-floor80-rescue.json'))
checks = []
def cmp(path, a, b, tol=0.002):
    ok = (a is None and b is None) or (a is not None and b is not None and abs(a - b) <= tol)
    checks.append((path, a, b, ok))

cmp('legs', mine['legs'], orig['legs'])
for sec in ('screen', 'holdout'):
    for f in ('n', 'strat_sharpe', 'spy_sharpe', 'gate'):
        cmp(f'{sec}.{f}', mine[sec][f], orig[sec][f])
    cmp(f'{sec}.pass', float(mine[sec]['pass']), float(orig[sec]['pass']))
for f in ('n_days', 'strat_sharpe', 'spy_sharpe'):
    cmp(f'bear.{f}', mine['bear'][f], orig['bear'][f])
cmp('bear.pass', float(mine['bear']['pass']), float(orig['bear']['pass']))
for f in ('strat_sharpe', 'spy_sharpe', 'strat_cum', 'spy_cum', 'strat_maxdd', 'spy_maxdd'):
    cmp(f'full.{f}', mine['full'][f], orig['full'][f])
cmp('compliant', float(mine['compliant']), float(orig['compliant']))

n_ok = sum(1 for _, _, _, ok in checks if ok)
print(f'RECHECK: {n_ok}/{len(checks)} match (tol 0.002)')
for path, a, b, ok in checks:
    print(('  OK  ' if ok else '  FAIL'), path, '| mine:', a, '| orig:', b)
json.dump({'item': 'r25-cppi-floor80-rescue', 'n_ok': n_ok, 'n_total': len(checks),
           'checks': [{'path': p, 'mine': a, 'orig': b, 'ok': ok}
                      for p, a, b, ok in checks]},
          open('recheck_cppi-floor80.json', 'w'), indent=1)
