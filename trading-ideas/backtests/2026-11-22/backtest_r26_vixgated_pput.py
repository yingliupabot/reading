"""r26-vixgated-pput — A11 VIX-gated PPUT (PRE_REGISTER §3 + §3a).
Gate for calendar month M uses VIX close at the 3rd-Friday roll of month M-1
(no look-ahead; first gated month 2006-02, 2006-01 forced SPY).
Gated months: PPUT monthly net return; else SPY. Cost: 5bps per PPUT month
+ 5bps on switch months.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
from lib import report, fmt

SPY = pd.read_csv('SPY_daily.csv', index_col=0, parse_dates=True)['Adj Close'].sort_index()
SPY_D = SPY.pct_change(fill_method=None).dropna()
VIX = pd.read_csv('cboe_VIX.csv', parse_dates=['DATE']).set_index('DATE')['CLOSE'].sort_index()
PPUT = pd.read_csv('cboe_PPUT.csv', parse_dates=['DATE']).set_index('DATE').sort_index()
PPUT = PPUT[PPUT.columns[0]].astype(float)
PPUT_D = PPUT.pct_change(fill_method=None).dropna()

def third_friday(year, month):
    days = pd.date_range(f'{year}-{month:02d}-01', periods=31, freq='D')
    days = [d for d in days if d.month == month and d.weekday() == 4]
    return days[2]

def vix_at_roll(year, month):
    tf = third_friday(year, month)
    avail = VIX[VIX.index <= tf]
    return float(avail.iloc[-1]), avail.index[-1]

months = pd.period_range('2006-01', '2026-11', freq='M')
gated = {}
for m in months:
    if m == pd.Period('2006-01', 'M'):
        gated[m] = False
        continue
    prev = m - 1
    v, d = vix_at_roll(prev.year, prev.month)
    gated[m] = v <= 20
    if m.year in (2008, 2020, 2022) and m.month in (1, 2, 3, 9, 10):
        print(f'  gate {m}: roll {d.date()} VIX={v:.2f} -> {"PPUT" if gated[m] else "SPY"}')

# monthly returns
spy_m = (1 + SPY_D).resample('M').prod() - 1
spy_m.index = spy_m.index.to_period('M')
pput_m = (1 + PPUT_D).resample('M').prod() - 1
pput_m.index = pput_m.index.to_period('M')

rows = []
prev_gate = None
n_gated = 0
for m in months:
    g = gated[m]
    n_gated += int(g)
    r = float(pput_m.loc[m]) if g else float(spy_m.loc[m])
    cost = 0.0
    if g:
        cost += 0.0005
    if prev_gate is not None and g != prev_gate:
        cost += 0.0005
    rows.append((m, g, r - cost))
    prev_gate = g
strat_m = pd.Series({m: r for m, g, r in rows})
print(f'gated months: {n_gated}/{len(months)} ({100*n_gated/len(months):.1f}%)')

# daily series: splice by month gate; cost on last trading day of PPUT/switch months
strat_d = pd.Series(index=SPY_D.index, dtype=float)
switch_months = set()
prev_gate = None
for m in months:
    g = gated[m]
    if prev_gate is not None and g != prev_gate:
        switch_months.add(m)
    prev_gate = g
for d, r in SPY_D.items():
    m = d.to_period('M')
    if m not in gated:
        continue
    if gated[m]:
        strat_d.loc[d] = float(PPUT_D.loc[d]) if d in PPUT_D.index else np.nan
    else:
        strat_d.loc[d] = float(r)
strat_d = strat_d.dropna()
# deduct costs on last trading day of each month
for m in months:
    cost = 0.0
    if gated[m]:
        cost += 0.0005
    if m in switch_months:
        cost += 0.0005
    if cost:
        last = strat_d[strat_d.index.to_period('M') == m].index[-1]
        strat_d.loc[last] -= cost

out = report('r26-vixgated-pput', strat_d, strat_m, 12, SPY, spy_m.loc[months], len(months), '2006-01->2026-11')
print(f"== r26-vixgated-pput n={len(months)} "
      f"screen {fmt(out['screen']['strat_sharpe'])}/{fmt(out['screen']['spy_sharpe'])} "
      f"gate {fmt(out['screen']['gate'])} pass={out['screen']['pass']} | "
      f"holdout {fmt(out['holdout']['strat_sharpe'])}/{fmt(out['holdout']['spy_sharpe'])} "
      f"gate {fmt(out['holdout']['gate'])} pass={out['holdout']['pass']} | "
      f"bear {fmt(out['bear']['strat_sharpe'])}/{fmt(out['bear']['spy_sharpe'])} "
      f"pass={out['bear']['pass']} | full {fmt(out['full']['strat_sharpe'])}/{fmt(out['full']['spy_sharpe'])} "
      f"cum {fmt(out['full']['strat_cum']*100,1)}%/{fmt(out['full']['spy_cum']*100,1)}% "
      f"mdd {fmt(out['full']['strat_maxdd']*100,1)}% | COMPLIANT={out['compliant']}")
json.dump(out, open('results_r26-vixgated-pput.json', 'w'), indent=1, default=str)
json.dump({'gated_months': n_gated, 'gated': {str(k): bool(v) for k, v in gated.items()}},
          open('results_r26-vixgated-pput_gates.json', 'w'), indent=1)
