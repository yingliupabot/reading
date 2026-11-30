import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
import lib

close = pd.read_pickle('panel_close.pkl')
sectors = ['XLB','XLE','XLF','XLI','XLK','XLP','XLU','XLV','XLY']
px = close[sectors + ['SPY']].dropna(how='all')
px = px[(px.index >= '2006-01-01') & (px.index <= '2026-10-30')]
# FIX 2026-11-08: panel index includes BTC weekend rows (SPY NaN there); restrict to
# SPY trading days so weekend zero-returns do not distort rolling correlations.
px = px[px['SPY'].notna()]
rets = px[sectors].pct_change()
spy_ret = px['SPY'].pct_change()

def mean_pair_corr(rets, w):
    rc = rets.rolling(w).corr()  # MultiIndex (date, ticker) x tickers
    # mean of upper triangle per date
    out = {}
    for date, g in rc.groupby(level=0):
        m = g.values
        iu = np.triu_indices(len(sectors), k=1)
        vals = m[iu]
        out[date] = np.nanmean(vals)
    return pd.Series(out).sort_index()

corr20 = mean_pair_corr(rets, 20)
corr60 = mean_pair_corr(rets, 60)
trig = (corr20 > 1.15 * corr60).fillna(False)
hedge = trig.shift(1).fillna(False)  # next trading day
print('trigger days:', int(trig.sum()), 'hedge days:', int(hedge.sum()))

strat = spy_ret.copy()
# on hedge days: market exposure 0, pay 10bps round-trip cost on short notional
strat[hedge] = -0.001
strat = strat.dropna()
spy_s = spy_ret.loc[strat.index]
spy_close = px['SPY'].loc[strat.index]
rep = lib.report('r12-corr-accel-overlay', strat, lib.monthly_returns(strat), 12,
                 spy_close, lib.monthly_returns(spy_s), int(hedge.sum()) * 2,
                 '2006-01->2026-10', strat_freq=12, spy_freq=12)
rep['trigger_days'] = int(trig.sum()); rep['hedge_days'] = int(hedge.sum())
print(json.dumps(rep, indent=1, default=str))
json.dump(rep, open('results_corraccel.json','w'), indent=1, default=str)
