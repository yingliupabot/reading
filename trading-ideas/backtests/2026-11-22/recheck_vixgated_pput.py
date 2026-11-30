"""Independent recheck: r26-vixgated-pput (seed 20261122 pick).
Fresh implementation, no lib import. Recomputes every reported number from
the raw CBOE/SPY CSVs and compares to results_r26-vixgated-pput.json (tol 0.002).
"""
import pandas as pd, numpy as np, json

def sharpe(r, freq):
    r = np.asarray(r, dtype=float)
    r = r[~np.isnan(r)]
    return float(r.mean() / r.std(ddof=1) * np.sqrt(freq))

def cumret(r):
    r = np.asarray(r, dtype=float)
    return float(np.prod(1 + r) - 1)

def maxdd(r):
    eq = np.cumprod(1 + np.asarray(r, dtype=float))
    return float((eq / np.maximum.accumulate(eq) - 1).min())

SPY = pd.read_csv('SPY_daily.csv', index_col=0, parse_dates=True)['Adj Close'].sort_index()
spy_d = SPY.pct_change().dropna()
VIX = pd.read_csv('cboe_VIX.csv', parse_dates=['DATE']).set_index('DATE')['CLOSE'].sort_index()
PPUT = pd.read_csv('cboe_PPUT.csv', parse_dates=['DATE']).set_index('DATE').sort_index()
PPUT = PPUT[PPUT.columns[0]].astype(float)
pput_d = PPUT.pct_change().dropna()

# 3rd Friday of a month
def third_friday(y, m):
    fridays = [d for d in pd.date_range(f'{y}-{m:02d}-01', periods=31, freq='D')
               if d.month == m and d.weekday() == 4]
    return fridays[2]

months = pd.period_range('2006-01', '2026-11', freq='M')
gate = {}
for m in months:
    if m == pd.Period('2006-01', 'M'):
        gate[m] = False
        continue
    prev = m - 1
    tf = third_friday(prev.year, prev.month)
    v = float(VIX[VIX.index <= tf].iloc[-1])
    gate[m] = v <= 20.0

spy_m = (1 + spy_d).resample('M').prod() - 1
spy_m.index = spy_m.index.to_period('M')
pput_m = (1 + pput_d).resample('M').prod() - 1
pput_m.index = pput_m.index.to_period('M')

strat_m, prev = [], None
for m in months:
    g = gate[m]
    r = float(pput_m.loc[m]) if g else float(spy_m.loc[m])
    c = (0.0005 if g else 0.0) + (0.0005 if (prev is not None and g != prev) else 0.0)
    strat_m.append(r - c)
    prev = g
strat_m = pd.Series(strat_m, index=months)
spy_m = spy_m.loc[months]

k = int(len(strat_m) * 0.8)
s_scr, s_hold = strat_m.iloc[:k], strat_m.iloc[k:]
b_scr, b_hold = spy_m.iloc[:k], spy_m.iloc[k:]

# bear segment: days inside SPY >=20% drawdown
px = SPY.sort_index()
dd = px / px.cummax() - 1
bear_days = dd[dd <= -0.20].index
strat_d = pd.Series(index=spy_d.index, dtype=float)
for d, r in spy_d.items():
    m = d.to_period('M')
    if m in gate:
        strat_d.loc[d] = float(pput_d.loc[d]) if (gate[m] and d in pput_d.index) else float(r)
strat_d = strat_d.dropna()
# costs on last trading day of PPUT/switch months
prev = None
switch = set()
for m in months:
    if prev is not None and gate[m] != prev:
        switch.add(m)
    prev = gate[m]
for m in months:
    c = (0.0005 if gate[m] else 0.0) + (0.0005 if m in switch else 0.0)
    if c:
        last = strat_d[strat_d.index.to_period('M') == m].index[-1]
        strat_d.loc[last] -= c
sb = strat_d.loc[strat_d.index.intersection(bear_days)]
bb = spy_d.loc[spy_d.index.intersection(bear_days)]

got = {
    'n': len(strat_m),
    'screen_strat': sharpe(s_scr, 12), 'screen_spy': sharpe(b_scr, 12),
    'screen_gate': max(0.6, sharpe(b_scr, 12) + 0.5),
    'holdout_strat': sharpe(s_hold, 12), 'holdout_spy': sharpe(b_hold, 12),
    'holdout_gate': max(0.6, sharpe(b_hold, 12) + 0.5),
    'bear_strat': sharpe(sb, 252), 'bear_spy': sharpe(bb, 252),
    'bear_n': len(sb),
    'full_strat': sharpe(strat_m, 12), 'full_spy': sharpe(spy_m, 12),
    'strat_cum': cumret(strat_m), 'spy_cum': cumret(spy_m),
    'strat_mdd': maxdd(strat_m), 'spy_mdd': maxdd(spy_m),
    'gated_months': sum(gate.values()),
}
ref = json.load(open('results_r26-vixgated-pput.json'))
exp = {
    'n': ref['n_native'],
    'screen_strat': ref['screen']['strat_sharpe'], 'screen_spy': ref['screen']['spy_sharpe'],
    'screen_gate': ref['screen']['gate'],
    'holdout_strat': ref['holdout']['strat_sharpe'], 'holdout_spy': ref['holdout']['spy_sharpe'],
    'holdout_gate': ref['holdout']['gate'],
    'bear_strat': ref['bear']['strat_sharpe'], 'bear_spy': ref['bear']['spy_sharpe'],
    'bear_n': ref['bear']['n_days'],
    'full_strat': ref['full']['strat_sharpe'], 'full_spy': ref['full']['spy_sharpe'],
    'strat_cum': ref['full']['strat_cum'], 'spy_cum': ref['full']['spy_cum'],
    'strat_mdd': ref['full']['strat_maxdd'], 'spy_mdd': ref['full']['spy_maxdd'],
    'gated_months': 165,
}
ok = 0
for key in exp:
    g, e = got[key], exp[key]
    match = abs(g - e) <= 0.002 if isinstance(e, float) else g == e
    ok += int(match)
    print(f"{key:15s} got {g!r:>22} expected {e!r:>22} {'OK' if match else 'MISMATCH'}")
print(f'RECHECK: {ok}/{len(exp)} match (tol 0.002)')
json.dump({'got': got, 'expected': exp, 'match': ok, 'total': len(exp)},
          open('recheck_vixgated-pput.json', 'w'), indent=1, default=str)
