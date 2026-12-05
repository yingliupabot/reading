import json, numpy as np, pandas as pd
df = pd.read_parquet('PredictorLSretWide.parquet')
d = pd.to_datetime(df.iloc[:,0]); df.index = d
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

for sig in ['SmileSlope','EarningsStreak','DivSeason','dCPVolSpread','AnnouncementReturn','XFIN','CPVolSpread','IndRetBig']:
    s = df[sig].loc['2006-01-31':'2025-12-31'].dropna()
    n = len(s); cut = int(n*0.8)
    sel_idx, hold_idx = s.index[:cut], s.index[cut:]
    spy_s, spy_h = sharpe(spy_ret.loc[sel_idx]), sharpe(spy_ret.loc[hold_idx])
    bear = dd_m.loc[s.index] <= -0.20
    b_sig, b_spy = sharpe(s[bear]), sharpe(spy_ret.loc[s.index][bear])
    print(f"{sig}: n={n} {s.index[0].date()}->{s.index[-1].date()} | sel {sel_idx[0].date()}->{sel_idx[-1].date()} "
          f"Sharpe {sharpe(s.loc[sel_idx]):.3f} vs gate {max(0.6,spy_s+0.5):.3f} (SPY {spy_s:.3f}) | "
          f"hold {hold_idx[0].date()}->{hold_idx[-1].date()} n={len(hold_idx)} Sharpe {sharpe(s.loc[hold_idx]):.3f} vs gate {max(0.6,spy_h+0.5):.3f} (SPY {spy_h:.3f}) | "
          f"bear n={bear.sum()} Sharpe {b_sig:.3f} vs SPY {b_spy:.3f} | full {sharpe(s):.3f} mean {s.mean()*100:.3f}%/mo")
