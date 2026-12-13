"""Batch6 D/G/H + COT. PRE_REGISTER_batch6.md."""
import json, os, urllib.request, urllib.parse
import numpy as np, pandas as pd
from common_bt import *
from backtest_batch4 import fetch_ohlc, gate_daily, END

spy=fetch_ohlc("SPY")
summary={}
# r341 sector winner short
sectors=["XLB","XLE","XLF","XLI","XLK","XLP","XLU","XLV","XLY"]
dfs={t:fetch_ohlc(t) for t in sectors}
close=pd.DataFrame({t:dfs[t].close for t in sectors})
openp=pd.DataFrame({t:dfs[t].open for t in sectors})
ret=close.pct_change()
pnl={bps:pd.Series(0.0,index=spy.index) for bps in (5,10,20)}; trades=0
winner=ret.idxmax(axis=1)
for i in range(1,len(close)):
    d=close.index[i]
    if d>END or d<pd.Timestamp("2006-02-01"): continue
    w=winner.iloc[i-1]
    if pd.isna(w): continue
    r=-(close[w].iloc[i]/openp[w].iloc[i]-1); trades+=1
    for bps in pnl: pnl[bps].loc[d]+=r-2*bps/10000-0.005/252
outs={bps:p.loc["2006-02-01":END]+rf_series(p.loc["2006-02-01":END].index) for bps,p in pnl.items()}
summary["r341"]=gate_daily("r341-sector-etf-yesterday-winner-short",outs,spy.adj,
 {"id":"r341-sector-etf-yesterday-winner-short","trades_legs":trades*2,"entries":trades,
  "source":"HN Show HN sector reversal"},turnover=trades*2,has_short=True)["tier"]
# r342 BTC active addresses
path=os.path.join(WORK,"btc_addresses.json")
if not os.path.exists(path):
    req=urllib.request.Request("https://api.blockchain.info/charts/n-unique-addresses?timespan=all&sampled=false&format=json",headers={"User-Agent":"Mozilla/5.0"})
    open(path,"wb").write(urllib.request.urlopen(req,timeout=60).read())
vals=json.load(open(path))["values"]
addr=pd.Series([v["y"] for v in vals],index=pd.to_datetime([v["x"] for v in vals],unit="s").normalize())
print("addr",len(addr),addr.index[0].date(),addr.index[-1].date())
btc=fetch_ohlc("BTC-USD")
panel=pd.DataFrame({"BTC":btc.adj,"SPY":spy.adj})
ma=addr.rolling(28).mean(); sig=(ma>ma.shift(28)).astype(float)
rows={}
for d in pd.date_range("2013-01-07",END,freq="W-MON"):
    s=sig.loc[:d]
    if len(s): rows[d]=float(s.iloc[-1])
w=pd.DataFrame({"BTC":pd.Series(rows)}); w["CASH"]=1-w.BTC
outs={}
for bps in (5,10,20):
    s,turn,legs=strat_daily(panel,w,cost_bps=bps); outs[bps]=s.loc["2013-01-08":END]
summary["r342"]=gate_daily("r342-btc-active-address-momentum",outs,spy.adj,
 {"id":"r342-btc-active-address-momentum","trades_legs":int(legs),
  "source":"blockchain.info n-unique-addresses"},turnover=turn)["tier"]
# r343 sunshine
path=os.path.join(WORK,"nyc_cloud_hourly.json")
if not os.path.exists(path):
    u=("https://archive-api.open-meteo.com/v1/archive?latitude=40.71&longitude=-74.01"
       "&start_date=2006-01-01&end_date=2026-11-30&hourly=cloud_cover&timezone=America%2FNew_York")
    open(path,"wb").write(urllib.request.urlopen(u,timeout=120).read())
d=json.load(open(path))
times=pd.to_datetime(d["hourly"]["time"]); cloud=pd.Series(d["hourly"]["cloud_cover"],index=times)
morning=cloud[(cloud.index.hour>=6)&(cloud.index.hour<9)].groupby(cloud.index[(cloud.index.hour>=6)&(cloud.index.hour<9)].normalize()).mean()
print("morning cloud",len(morning),morning.index[0].date(),morning.index[-1].date())
# deseasonalize expanding by day-of-year, expanding median of deseasonalized
doy=morning.index.dayofyear
hist={}
des=pd.Series(index=morning.index,dtype=float)
for i,(dt,v) in enumerate(morning.items()):
    h=hist.get(dt.dayofyear,[])
    if len(h)>=3: des.iloc[i]=v-np.mean(h)
    hist.setdefault(dt.dayofyear,[]).append(v)
med=des.expanding().median().shift(1)
signal=(des<med)
pnl={bps:pd.Series(0.0,index=spy.index) for bps in (5,10,20)}; trades=0
for dt in spy.index:
    if dt<pd.Timestamp("2009-01-01") or dt>END: continue
    if signal.get(dt,False):
        r=spy.close.loc[dt]/spy.open.loc[dt]-1; trades+=1
        for bps in pnl: pnl[bps].loc[dt]+=r-2*bps/10000
outs={bps:p.loc["2009-01-01":END]+rf_series(p.loc["2009-01-01":END].index) for bps,p in pnl.items()}
summary["r343"]=gate_daily("r343-nyc-sunshine-spy",outs,spy.adj,
 {"id":"r343-nyc-sunshine-spy","trades_legs":trades*2,"entries":trades,
  "source":"Open-Meteo hourly cloud NYC"},turnover=trades*2)["tier"]
# r23 COT
path=os.path.join(WORK,"cot_13874A.json")
if not os.path.exists(path):
    q=urllib.parse.urlencode({"cftc_contract_market_code":"13874A","$limit":"50000",
      "$select":"report_date_as_yyyy_mm_dd,comm_positions_long_all,comm_positions_short_all",
      "$order":"report_date_as_yyyy_mm_dd"})
    req=urllib.request.Request("https://publicreporting.cftc.gov/resource/6dca-aqww.json?"+q,
                               headers={"User-Agent":"Mozilla/5.0"})
    open(path,"wb").write(urllib.request.urlopen(req,timeout=60).read())
rows=json.load(open(path))
cot=pd.DataFrame(rows); cot["date"]=pd.to_datetime(cot.report_date_as_yyyy_mm_dd)
cot=cot.set_index("date").sort_index()
net=cot.comm_positions_long_all.astype(float)-cot.comm_positions_short_all.astype(float)
idx52=(net-net.rolling(52).min())/(net.rolling(52).max()-net.rolling(52).min())*100
print("cot",len(cot),cot.index[0].date(),cot.index[-1].date())
state,rowsd,switches=0,{},0
for dt,v in idx52.dropna().items():
    pub=dt+pd.Timedelta(days=3)  # Tue report -> Fri publish
    if pub>END: break
    new=1 if v>=80 else (0 if v<=20 else state)
    if new!=state: switches+=1; state=new
    rowsd[pub]=state
w=pd.DataFrame({"SPY":pd.Series(rowsd)}); w["CASH"]=1-w.SPY
w=w.loc["2006-01-01":END]
panel2=pd.DataFrame({"SPY":spy.adj})
outs={}
for bps in (5,10,20):
    s,turn,legs=strat_daily(panel2,w,cost_bps=bps); outs[bps]=s.loc[:END]
print("cot switches",switches,"legs",legs)
summary["r23"]=gate_daily("r23-cot-commercials",outs,spy.adj,
 {"id":"r23-cot-commercials","trades_legs":int(legs),"switches":switches,
  "source":"CFTC Socrata Legacy 13874A"},turnover=turn)["tier"]
json.dump(summary,open("batch6_summary.json","w"),indent=1); print(summary)
