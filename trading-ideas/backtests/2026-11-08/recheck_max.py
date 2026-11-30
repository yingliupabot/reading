# Independent recheck of r12-max-lottery. No lib import. Recomputes from raw closes.
import pandas as pd, numpy as np, json

close_all = pd.read_pickle('panel_close.pkl')
tickers = [l.strip() for l in open('sp500_tickers.txt') if l.strip()]
C = close_all[tickers]
R = C.pct_change()
spy = close_all['SPY']
SPY = spy.pct_change()

months = pd.period_range('2006-02', '2026-10', freq='M')
# precompute monthly MAX (max daily return in that calendar month) per stock
max_by_month = {}
for m in pd.period_range('2006-01', '2026-09', freq='M'):
    rows = R[R.index.to_period('M') == m]
    max_by_month[m] = rows.max()

def sharpe(x, freq):
    x = np.asarray(x, dtype=float); x = x[~np.isnan(x)]
    if len(x) < 2 or x.std(ddof=1) == 0: return None
    return float(x.mean() / x.std(ddof=1) * np.sqrt(freq))

strat_daily, legs = [], 0
prev = {}
for hm in months:
    sig = max_by_month[hm - 1].dropna()
    if len(sig) < 50: continue
    lo, hi = np.quantile(sig.values, 0.1), np.quantile(sig.values, 0.9)
    L = set(sig[sig <= lo].index); S = set(sig[sig >= hi].index)
    w = {t: 1/len(L) for t in L}; w.update({t: -1/len(S) for t in S})
    keys = set(w) | set(prev)
    to = 0.5 * sum(abs(w.get(t, 0) - prev.get(t, 0)) for t in keys)
    for t in keys:
        mo = 1 if prev.get(t, 0) > 0 else (-1 if prev.get(t, 0) < 0 else 0)
        mn = 1 if w.get(t, 0) > 0 else (-1 if w.get(t, 0) < 0 else 0)
        if mo != mn: legs += 2 if (mo and mn and mo != mn) else 1
    prev = w
    rows = R[R.index.to_period('M') == hm]
    lr = rows[list(L)].mean(axis=1, skipna=True)
    sr = rows[list(S)].mean(axis=1, skipna=True)
    d = (lr.fillna(0) - sr.fillna(0))
    d.iloc[0] -= 0.0005 * to
    strat_daily.append(d)
sd = pd.concat(strat_daily).sort_index()
sm = sd.resample('M').apply(lambda x: (1 + x).prod() - 1)
bm = SPY.loc[sd.index]
sm_spy = bm.resample('M').apply(lambda x: (1 + x).prod() - 1)
n = len(sm); k = int(n * 0.8)
def gate(s, b): return max(0.6, (s or 0) + 0.5)
sc_s, sc_b = sharpe(sm.values[:k], 12), sharpe(sm_spy.values[:k], 12)
ho_s, ho_b = sharpe(sm.values[k:], 12), sharpe(sm_spy.values[k:], 12)
# bear days: SPY drawdown >= 20% (daily closes)
px = spy.loc[sd.index]
dd = px / px.cummax() - 1
mask = dd <= -0.20
b_s = sharpe(sd.values[mask.values], 252); b_b = sharpe(bm.values[mask.values], 252)
out = {
 'legs': legs, 'n_months': n,
 'screen': {'strat': round(sc_s,3), 'spy': round(sc_b,3), 'gate': round(gate(sc_s, sc_b),3), 'pass': sc_s >= gate(sc_s, sc_b)},
 'holdout': {'strat': round(ho_s,3), 'spy': round(ho_b,3), 'gate': round(gate(ho_s, ho_b),3), 'pass': ho_s >= gate(ho_s, ho_b)},
 'bear': {'strat': round(b_s,3) if b_s is not None else None, 'spy': round(b_b,3) if b_b is not None else None, 'pass': (b_s is not None and b_s >= b_b)},
 'full': {'strat': round(sharpe(sm.values,12),3), 'spy': round(sharpe(sm_spy.values,12),3),
          'strat_cum': round(float((1+sm).prod()-1),4), 'spy_cum': round(float((1+sm_spy).prod()-1),4)},
}
print(json.dumps(out, indent=1))
orig = json.load(open('results_max.json'))
print('--- original (lib) ---')
print('legs', orig['legs'], 'screen', {k: (round(v,3) if isinstance(v,float) else v) for k,v in orig['screen'].items()},
      'holdout', {k: (round(v,3) if isinstance(v,float) else v) for k,v in orig['holdout'].items()},
      'bear', {k: (round(v,3) if isinstance(v,float) else v) for k,v in orig['bear'].items()},
      'full', {k: (round(v,3) if isinstance(v,float) else v) for k,v in orig['full'].items()})
