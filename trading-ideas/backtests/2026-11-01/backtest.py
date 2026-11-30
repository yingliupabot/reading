import pandas as pd, numpy as np, json, math
D='.'
px=pd.read_csv(f'{D}/prices.csv', index_col=0, parse_dates=True)
rets=px.pct_change()
panel=pd.read_csv(f'{D}/panel.csv')  # ticker, rebalance_year, filingDate, words, neg, neg_share
tickers=[c for c in px.columns if c!='SPY']
# rebalance dates: first trading day in July each year
reb_dates={}
for Y in range(2011,2027):
    cand=px.index[(px.index.year==Y)&(px.index.month==7)]
    reb_dates[Y]=cand[0]
# holdings per period
holdings={}  # date -> (long list, short list)
for Y in range(2011,2027):
    sub=panel[(panel.rebalance_year==Y)].dropna(subset=['neg_share']).sort_values('neg_share')
    if len(sub)<10: 
        print('WARN year',Y,'only',len(sub),'toned names'); continue
    long=list(sub.ticker.head(5)); short=list(sub.ticker.tail(5))
    holdings[reb_dates[Y]]=(long,short)
    print(Y, reb_dates[Y].date(), 'LONG', long, 'SHORT', short)
# daily portfolio
dates=px.index
strat=pd.Series(index=dates, dtype=float)
cur=None; prev=None; entries=0; changes=0
cost_drag={}
for d in dates:
    if d in holdings:
        prev=cur; cur=holdings[d]
        if prev is None:
            entries+=10; changes+=10
            cost_drag[d]=0.0005*2  # initial entry both legs
        else:
            lc=len(set(cur[0])-set(prev[0])); sc=len(set(cur[1])-set(prev[1]))
            entries+=lc+sc; changes+=2*(lc+sc)
            cost_drag[d]=0.0005*(lc/5+sc/5)
    if cur is None: continue
    l, s = cur
    lr=rets.loc[d, l].mean(); sr=rets.loc[d, s].mean()
    if pd.isna(lr) or pd.isna(sr): continue
    r=lr-sr-cost_drag.get(d,0.0)
    strat[d]=r
strat=strat.dropna()
# equal-weight cohort baseline (buy-hold same 27, rebalanced? simple: daily mean return of all 27)
cohort_ret=rets[tickers].mean(axis=1).dropna()
spy_ret=rets['SPY'].dropna()
def sharpe(s): 
    s=s.dropna()
    return float(s.mean()/s.std()*math.sqrt(252)) if len(s)>10 and s.std()>0 else float('nan')
def cum(s): return float((1+s).prod()-1)
def maxdd(s):
    w=(1+s).cumprod(); return float((w/w.cummax()-1).min())
# bear days via SPY drawdown
spy_px=px['SPY']; dd=spy_px/spy_px.cummax()-1; bear=dd<=-0.20
cut=pd.Timestamp('2023-10-03')
sel=strat[strat.index<=cut]; hold=strat[strat.index>cut]
sel_spy=spy_ret[spy_ret.index<=cut]; hold_spy=spy_ret[spy_ret.index>cut]
bear_strat=strat[bear.reindex(strat.index).fillna(False)]
bear_spy=spy_ret[bear.reindex(spy_ret.index).fillna(False)]
out={
 'window':[str(strat.index[0].date()), str(strat.index[-1].date())],
 'n_days':len(strat), 'entries':int(entries), 'position_changes':int(changes),
 'selection':{'dates':[str(sel.index[0].date()),str(sel.index[-1].date())],'n':len(sel),
   'strat_sharpe':sharpe(sel),'spy_sharpe':sharpe(sel_spy),'gate':max(0.6,sharpe(sel_spy)+0.5),
   'strat_cum_compounded':cum(sel),'spy_cum':cum(sel_spy)},
 'holdout':{'dates':[str(hold.index[0].date()),str(hold.index[-1].date())],'n':len(hold),
   'strat_sharpe':sharpe(hold),'spy_sharpe':sharpe(hold_spy),'gate':max(0.6,sharpe(hold_spy)+0.5),
   'strat_cum_compounded':cum(hold),'spy_cum':cum(hold_spy)},
 'full':{'strat_sharpe':sharpe(strat),'spy_sharpe':sharpe(spy_ret),'cohort_sharpe':sharpe(cohort_ret),
   'strat_cum_compounded':cum(strat),'spy_cum':cum(spy_ret),'cohort_cum':cum(cohort_ret),
   'strat_maxdd':maxdd(strat),'spy_maxdd':maxdd(spy_ret),'cohort_maxdd':maxdd(cohort_ret)},
 'bear':{'n_days':int(bear_strat.__len__()),'strat_sharpe':sharpe(bear_strat),'spy_sharpe':sharpe(bear_spy)},
 'nonbear':{'strat_sharpe':sharpe(strat[~bear.reindex(strat.index).fillna(False)]),
   'spy_sharpe':sharpe(spy_ret[~bear.reindex(spy_ret.index).fillna(False)])},
}
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open(f'{D}/backtest_results.json','w'), indent=2, ensure_ascii=False)
strat.to_csv(f'{D}/strategy_series.csv')
