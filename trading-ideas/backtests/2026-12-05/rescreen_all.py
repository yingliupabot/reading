import json, numpy as np, pandas as pd
df = pd.read_parquet('PredictorLSretWide.parquet')
d = pd.to_datetime(df.iloc[:,0]); df = df.drop(columns=[df.columns[0]]); df.index = d
df.index = df.index.to_period('M').to_timestamp('M')
raw = json.load(open('spy_mo.json'))
res = raw['chart']['result'][0]
spy = pd.Series(res['indicators']['adjclose'][0]['adjclose'],
                index=pd.to_datetime(res['timestamp'], unit='s')).resample('ME').last()
spy_ret = spy.pct_change().dropna()
spy_ret.index = spy_ret.index.to_period('M').to_timestamp('M')
peak = spy.cummax(); dd = spy/peak - 1
dd_m = dd.copy(); dd_m.index = dd_m.index.to_period('M').to_timestamp('M')
def sharpe(r):
    r = r.dropna()
    return r.mean()/r.std(ddof=1)*np.sqrt(12) if len(r)>=12 and r.std(ddof=1)!=0 else np.nan
out=[]
for col in df.columns:
    s = df[col].loc['2006-01-31':'2025-12-31'].dropna()
    n=len(s)
    if n < 180:  # <15y effective window -> fails monthly window floor
        out.append((col,n,None,None,None,None,'SHORT')); continue
    cut=int(n*0.8); si, hi = s.index[:cut], s.index[cut:]
    ss, sh = sharpe(s.loc[si]), sharpe(s.loc[hi])
    gs, gh = max(0.6, sharpe(spy_ret.loc[si])+0.5), max(0.6, sharpe(spy_ret.loc[hi])+0.5)
    bear = dd_m.loc[s.index] <= -0.20
    bs, bspy = sharpe(s[bear]), sharpe(spy_ret.loc[s.index][bear])
    verdict = 'PASS' if (ss>=gs and sh>=gh and bs>=bspy) else ''
    out.append((col,n,round(ss,3),round(sh,3),round(bs,3),round(sharpe(s),3),verdict))
o=pd.DataFrame(out,columns=['signal','n','sel','hold','bear','full','verdict'])
o.to_csv('osap_screen_corrected.csv',index=False)
print(o[o.verdict=='PASS'].to_string(index=False))
print('n<180 (short window):', (o.verdict=='SHORT').sum())
print('pass sel:', ((o.sel.notna())&(o.sel>=1.15)).sum(), 'approx')
print(o.sort_values('full',ascending=False).head(8).to_string(index=False))
