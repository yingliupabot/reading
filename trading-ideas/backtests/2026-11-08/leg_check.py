import pandas as pd, numpy as np, pickle, sys
sys.path.insert(0,'.')
import lib
close = pd.read_pickle('panel_close.pkl')
sp500 = [t for t in open('sp500_tickers.txt').read().split() if t in close.columns]
close = close[sp500]
ret = close.pct_change()
signals = pickle.load(open('signals.pkl','rb'))
month_ends = pd.DatetimeIndex(sorted(signals.keys()))
hold_months = pd.period_range('2006-02','2026-10', freq='M')

def leg_cum(kind):
    long_rets, short_rets = [], []
    for hm in hold_months:
        keys = [k for k in month_ends if k.to_period('M') == (hm-1)]
        if not keys: continue
        sig = signals[keys[0]]
        if kind=='max':
            s = sig['max'].dropna()
            d,u = s.quantile(0.1), s.quantile(0.9)
            L, S = set(s[s<=d].index), set(s[s>=u].index)
        else:
            s = sig['ivol'].dropna()
            d,u = s.quantile(0.2), s.quantile(0.8)
            L, S = set(s[s<=d].index), set(s[s>=u].index)
        rows = ret.loc[ret.index.to_period('M')==hm]
        lr = rows[[t for t in L if t in rows.columns]].mean(axis=1, skipna=True)
        sr = rows[[t for t in S if t in rows.columns]].mean(axis=1, skipna=True)
        long_rets.append(lr); short_rets.append(sr)
    L = pd.concat(long_rets).sort_index(); S = pd.concat(short_rets).sort_index()
    print(kind, 'LONG leg: cum %.1f%%  Sharpe %.3f  months %d' % (((1+L.fillna(0)).prod()-1)*100, L.mean()/L.std()*np.sqrt(12), len(L.resample('M').last())))
    print(kind, 'SHORT leg: cum %.1f%%  Sharpe %.3f' % (((1+S.fillna(0)).prod()-1)*100, S.mean()/S.std()*np.sqrt(12)))
    print(kind, 'spread monthly Sharpe (no cost): %.3f' % ((L.fillna(0)-S.fillna(0)).resample('M').apply(lambda x:(1+x).prod()-1).pipe(lambda m: m.mean()/m.std()*np.sqrt(12))))

leg_cum('max'); leg_cum('ivol')
