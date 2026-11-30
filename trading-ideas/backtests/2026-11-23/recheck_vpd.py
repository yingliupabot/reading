"""Independent recheck of r27-vpd (random pick, seed 20261123).
Fresh implementation: no lib import, no reuse of backtest_r27_indices.py.
Recomputes everything from the raw CSVs and compares to results_r27-vpd.json
with tolerance 0.002.
"""
import pandas as pd, numpy as np, json, math

TOL = 0.002
res = json.load(open('results_r27-vpd.json'))

# --- load raw data independently ---
vpd = pd.read_csv('cboe_VPD.csv', parse_dates=['DATE']).set_index('DATE')['VPD'].astype(float)
spy = pd.read_csv('SPY_daily.csv', index_col=0, parse_dates=True)['Adj Close'].astype(float)
vpd = vpd.sort_index(); spy = spy.sort_index()

# daily gross returns
vpd_r = vpd.pct_change().dropna()
spy_r = spy.pct_change().dropna()

# cost: 5bps on the LAST TRADING DAY of each month (VPD monthly roll)
last_days = vpd_r.groupby([vpd_r.index.year, vpd_r.index.month]).tail(1).index
vpd_net = vpd_r.copy()
vpd_net.loc[vpd_net.index.intersection(last_days)] -= 0.0005
n_rolls = len(vpd_net.index.intersection(last_days))
print('roll events in full series:', n_rolls)

# monthly returns, window 2007-11 -> 2026-11
def mret(s):
    m = (1 + s).resample('M').prod() - 1
    m.index = m.index.to_period('M')
    return m
vm = mret(vpd_net)
sm = mret(spy_r)
vm = vm[(vm.index >= pd.Period('2007-11', 'M')) & (vm.index <= pd.Period('2026-11', 'M'))]
sm = sm[(sm.index >= pd.Period('2007-11', 'M')) & (sm.index <= pd.Period('2026-11', 'M'))]
assert len(vm) == 229 and len(sm) == 229, (len(vm), len(sm))

def shp(r, freq):
    r = np.asarray(r, dtype=float)
    r = r[~np.isnan(r)]
    return float(r.mean() / r.std(ddof=1) * math.sqrt(freq))

def cum(r):
    return float(np.prod(1 + np.asarray(r, dtype=float)) - 1)

def mdd(r):
    eq = np.cumprod(1 + np.asarray(r, dtype=float))
    return float((eq / np.maximum.accumulate(eq) - 1).min())

k = int(len(vm) * 0.8)  # 183
scr_v, hol_v = vm.iloc[:k], vm.iloc[k:]
scr_s, hol_s = sm.iloc[:k], sm.iloc[k:]

# bear segment: days where SPY is >=20% below running peak (daily, sqrt(252))
peak = spy.cummax()
dd = spy / peak - 1
bear_days = dd[dd <= -0.20].index
bv = vpd_net.reindex(bear_days).dropna()
bs = spy_r.reindex(bear_days).dropna()
common_bear = bv.index.intersection(bs.index)
bv, bs = bv.loc[common_bear], bs.loc[common_bear]

got = {
    'screen_n': len(scr_v),
    'screen_strat': shp(scr_v, 12), 'screen_spy': shp(scr_s, 12),
    'screen_gate': max(0.6, shp(scr_s, 12) + 0.5),
    'holdout_n': len(hol_v),
    'holdout_strat': shp(hol_v, 12), 'holdout_spy': shp(hol_s, 12),
    'holdout_gate': max(0.6, shp(hol_s, 12) + 0.5),
    'bear_n': len(bv),
    'bear_strat': shp(bv, 252), 'bear_spy': shp(bs, 252),
    'full_strat': shp(vm, 12), 'full_spy': shp(sm, 12),
    'full_strat_cum': cum(vm), 'full_spy_cum': cum(sm),
    'full_strat_mdd': mdd(vm), 'full_spy_mdd': mdd(sm),
    'roll_events': n_rolls,
}
exp = {
    'screen_n': res['screen']['n'],
    'screen_strat': res['screen']['strat_sharpe'], 'screen_spy': res['screen']['spy_sharpe'],
    'screen_gate': res['screen']['gate'],
    'holdout_n': res['holdout']['n'],
    'holdout_strat': res['holdout']['strat_sharpe'], 'holdout_spy': res['holdout']['spy_sharpe'],
    'holdout_gate': res['holdout']['gate'],
    'bear_n': res['bear']['n_days'],
    'bear_strat': res['bear']['strat_sharpe'], 'bear_spy': res['bear']['spy_sharpe'],
    'full_strat': res['full']['strat_sharpe'], 'full_spy': res['full']['spy_sharpe'],
    'full_strat_cum': res['full']['strat_cum'], 'full_spy_cum': res['full']['spy_cum'],
    'full_strat_mdd': res['full']['strat_maxdd'], 'full_spy_mdd': res['full']['spy_maxdd'],
    'roll_events': res['roll_events'],
}
n_ok = 0
for key in exp:
    g, e = got[key], exp[key]
    if isinstance(e, int):
        ok = (g == e)
    else:
        ok = abs(g - e) <= TOL
    n_ok += int(ok)
    print(f"{'OK ' if ok else 'FAIL'} {key}: got {g:.4f} expected {e} " +
          ('' if isinstance(e, int) else f"diff {abs(g-e):.5f}"))
print(f'{n_ok}/{len(exp)} match (tol {TOL})')
json.dump({'got': {k: (v if isinstance(v, int) else round(v, 4)) for k, v in got.items()},
           'match': f'{n_ok}/{len(exp)}'}, open('recheck_vpd.json', 'w'), indent=1)
