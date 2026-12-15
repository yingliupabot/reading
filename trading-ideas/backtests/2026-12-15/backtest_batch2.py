"""Batch2 2026-12-15: AH-1, AH-2, RSSB, Cooper180, HolyGrail. PRE_REGISTER_batch2.md."""
import io, os, re, urllib.request, zipfile, json
import numpy as np, pandas as pd
from common_bt import strat_daily, to_monthly, bear_mask_monthly, bear_mask_daily, run_gate, add_bear, summarize, write_results, WORK, rf_series

panel=pd.read_csv(os.path.join(WORK,"panel24.csv"),index_col=0,parse_dates=True)
panel=panel[panel["SPY"].notna()].sort_index(); P=panel.drop(columns=["^VIX"]); R=P.pct_change()

def finish_run(name,strat,spy,freq,legs,turn_yrs,by_cost,has_short=False,self_fin=False):
    bear=bear_mask_monthly(P["SPY"],strat.index) if freq=="M" else bear_mask_daily(P["SPY"],strat.index)
    out=run_gate(strat,spy,freq=freq,turnover_per_year=turn_yrs,strat_by_cost=by_cost,has_short=has_short,bear=bear,self_financing=self_fin)
    out=add_bear(out,strat,spy,bear); out["trades_legs"]=int(legs)
    if legs<100:
        out["tier_before_trades"]=out["tier"]; out["tier"]="blocked"
        out["reason"]="交易数%d<100判blocked探索性；原判定%s"%(legs,out["tier_before_trades"])
    print("\n===",name,"legs",legs); summarize(out)
    write_results("results_%s.json"%name,out,{"rule":name,"trials":1,"freq":freq})
    return out

def ah1():
    z=zipfile.ZipFile(os.path.join(WORK,"kf49.zip")); raw=z.read(z.namelist()[0]).decode("latin-1")
    lines=raw.splitlines(); start=None
    for i,l in enumerate(lines):
        if "Average Value Weighted Returns -- Monthly" in l: start=i; break
    header=[x.strip() for x in lines[start+1].split(",")[1:]]
    rows=[]
    for l in lines[start+2:]:
        p=[x.strip() for x in l.split(",")]
        if len(p)!=len(header)+1 or not (p[0].isdigit() and len(p[0])==6): 
            if rows: break
            continue
        rows.append((p[0],[float(x) for x in p[1:]]))
    ind=pd.DataFrame([r[1] for r in rows],columns=header,index=pd.PeriodIndex([r[0] for r in rows],freq="M"))/100
    ind=ind.replace([-99.99,-999],np.nan)
    import factors as _f; _ld=_f.load_factors("M",cache_dir=WORK)
    _per=pd.PeriodIndex([d.strftime("%Y-%m") for d in _ld["dates"]],freq="M")
    ff=pd.DataFrame(_ld["factors"],index=_per)
    print("kf49",ind.shape,ind.index[0],ind.index[-1],"ff",ff.shape,ff.index[0],ff.index[-1])
    mkt=(ff["Mkt-RF"]+ff["RF"])
    ind=ind.loc["2006-01":]; mkt=mkt.reindex(ind.index)
    excess=ind.sub(mkt,axis=0)
    weights=pd.DataFrame(0.0,index=ind.index,columns=ind.columns)
    for i,per in enumerate(ind.index):
        if i==0: continue
        m=per.month; prev=excess.iloc[i-1].dropna()
        if m in (2,5,8,11):  # M2 continuation
            for t in prev.nlargest(10).index: weights.iloc[i][t]=0.05
            for t in prev.nsmallest(10).index: weights.iloc[i][t]=-0.05
        elif m in (1,4,7,10):  # M1 reversal on M2
            for t in prev.nsmallest(10).index: weights.iloc[i][t]=0.05
            for t in prev.nlargest(10).index: weights.iloc[i][t]=-0.05
    gross=(weights*ind).sum(axis=1)
    rf=ff["RF"].reindex(ind.index).fillna(0)
    # cash months earn RF; active months capital in LS (net0) + collateral RF approx: add RF all months
    turn=weights.diff().abs().sum(axis=1).fillna(weights.abs().sum(axis=1))
    legs=int((weights.diff().abs()>1e-9).sum().sum())
    spy_m=to_monthly(R["SPY"]).reindex(ind.index)
    outs={}
    for bps in (5,10,20):
        s=gross+rf-turn*bps/10000-0.5*0.005/12*(weights.abs().sum(axis=1)>0)
        outs[bps]=s.dropna()
    common=outs[5].index.intersection(spy_m.dropna().index)
    return finish_run("ah1",outs[5][common],spy_m[common],"M",legs,turn.mean()*12,{b:outs[b][common] for b in (10,20)},has_short=True)

def fomc_dates():
    cache=os.path.join(WORK,"fomc_dates.csv")
    if os.path.exists(cache): return pd.to_datetime(pd.read_csv(cache)["date"])
    months={m:i+1 for i,m in enumerate("January February March April May June July August September October November December".split())}
    abbr={m[:3]:i+1 for i,m in enumerate("January February March April May June July August September October November December".split())}
    dates=[]
    for y in range(2006,2021):
        url="https://www.federalreserve.gov/monetarypolicy/fomchistorical%d.htm"%y
        req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"})
        h=urllib.request.urlopen(req,timeout=60).read().decode("utf-8","ignore")
        for m in re.finditer(r'>([A-Z][a-z]+ \d+(?:-\d+|-[A-Z][a-z]+ \d+)?) Meeting - (\d{4})<',h):
            label,yr=m.group(1).strip(),int(m.group(2))
            if yr!=y: continue
            mm=re.match(r'(\w+) (\d+)(?:-(\d+)|-(\w+) (\d+))?$',label)
            if not mm: print("unparsed",label,yr); continue
            if mm.group(4): mon,day=months[mm.group(4)],int(mm.group(5))
            elif mm.group(3): mon,day=months[mm.group(1)],int(mm.group(3))
            else: mon,day=months[mm.group(1)],int(mm.group(2))
            dates.append(pd.Timestamp(yr,mon,day))
    req=urllib.request.Request("https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm",headers={"User-Agent":"Mozilla/5.0"})
    h=urllib.request.urlopen(req,timeout=60).read().decode("utf-8","ignore")
    t=re.sub(r'<[^>]+>',' ',h); t=re.sub(r'\s+',' ',t)
    for y in range(2021,2027):
        i=t.find("%d FOMC Meetings"%y)
        if i<0: continue
        seg=t[i:i+2600]
        for m in re.finditer(r'(January|February|March|April|May|June|July|August|September|October|November|December|Jan/Feb|Apr/May|Jul/Aug|Oct/Nov) (\d+)-(\d+)\*? Statement',seg):
            label=m.group(1)
            if "/" in label:
                mon=abbr[label.split("/")[1]]; day=int(m.group(3))
            else:
                mon=months[label]; day=int(m.group(3))
            dates.append(pd.Timestamp(y,mon,day))
    dates=pd.DatetimeIndex(sorted(set(dates)))
    pd.DataFrame({"date":dates}).to_csv(cache,index=False)
    print("fomc",len(dates),dates[0],dates[-1]); return dates

def ah2():
    import factors as _f; _ld=_f.load_factors("D",cache_dir=WORK)
    ff=pd.DataFrame(_ld["factors"],index=pd.DatetimeIndex(_ld["dates"]))
    print("ff5d",ff.shape,ff.index[0],ff.index[-1])
    comp=ff[["SMB","HML","RMW","CMA","Mom"]].dropna()
    daily=comp.mean(axis=1)
    dates=fomc_dates()
    idx=daily.index; hold=pd.Series(0.0,index=idx)
    events=0
    for d in dates:
        pos=idx.searchsorted(d)
        # announcement day = first trading day >= d (usually d itself); hold prior 5 trading days
        if pos>=5 and pos<len(idx):
            hold.iloc[pos-5:pos]=1; events+=1
    daily=daily.loc["2006-01-01":]; hold=hold.reindex(daily.index).fillna(0)
    spy_d=R["SPY"].reindex(daily.index)
    common=daily.index.intersection(spy_d.dropna().index)
    daily,hold,spy_d=daily[common],hold[common],spy_d[common]
    legs=int(hold.diff().abs().sum())
    outs={}
    for bps in (5,10,20):
        cost=hold.diff().abs().fillna(hold.iloc[0])*bps/10000
        outs[bps]=hold*daily-cost
    return finish_run("ah2",outs[5],spy_d,"D",legs,legs/2/(len(daily)/252)*2,{b:outs[b] for b in (10,20)},has_short=True,self_fin=True)

def fetch_extra(tickers):
    from fetch_panel import fetch
    out={}
    for t in tickers:
        p=os.path.join(WORK,"yh_%s.csv"%t)
        if os.path.exists(p): df=pd.read_csv(p,index_col=0,parse_dates=True)
        else: df=fetch(t); df.to_csv(p)
        out[t]=df; s=df["adj"].dropna(); print(t,s.index[0].date(),s.index[-1].date(),len(s))
    return out

def rssb():
    ex=fetch_extra(["VT","IEI","BIL"])
    panel=P.copy()
    for t,df in ex.items(): panel[t]=df["adj"].reindex(panel.index)
    cols=["VT","SHY","IEI","IEF","TLT","BIL"]
    target=pd.Series({"VT":1.0,"SHY":0.25,"IEI":0.25,"IEF":0.25,"TLT":0.25,"BIL":-1.0})
    mret=panel[cols].resample("M").last().pct_change()
    mret=mret.loc["2008-07-31":].dropna()
    gross=mret.mul(target,axis=1).sum(axis=1)-0.005/12  # borrow on BIL short
    # drift turnover each month-end
    drift_turn=[]; w=target.copy()
    for d,row in mret.iterrows():
        grown=w*(1+row); tot=grown.sum()
        drifted=grown/tot if tot!=0 else target.copy()
        drift_turn.append((target-drifted).abs().sum()); w=target.copy()
    drift_turn=pd.Series(drift_turn,index=mret.index)
    spy_m=to_monthly(R["SPY"]); spy_m.index=spy_m.index.to_timestamp("M")
    # align spy monthly period end approx
    spy_s=pd.Series(spy_m.values,index=pd.DatetimeIndex([p.end_time.normalize() for p in to_monthly(R["SPY"]).index]))
    common=gross.index.intersection(spy_s.index)
    outs={bps:gross[common]-drift_turn[common]*bps/10000 for bps in (5,10,20)}
    for b in outs: outs[b].index=outs[b].index.to_period("M")
    spy_c=spy_s[common]; spy_c.index=spy_c.index.to_period("M")
    legs=int(len(common)*len(cols))
    return finish_run("rssb",outs[5],spy_c,"M",legs,float(drift_turn.mean()*12),{b:outs[b] for b in (10,20)},has_short=True)

def ohlc(t):
    df=pd.read_csv(os.path.join(WORK,"yh_%s.csv"%t),index_col=0,parse_dates=True).reindex(P.index)
    scale=df["adj"]/df["close"]
    return pd.DataFrame({"o":df["open"]*scale,"h":df["high"]*scale,"l":df["low"]*scale,"c":df["adj"]})

def cooper():
    d=ohlc("SPY"); sma10=d["c"].rolling(10).mean(); sma50=d["c"].rolling(50).mean()
    rng=d["h"]-d["l"]; pos=(d["c"]-d["l"])/rng
    setup=(d["c"]>sma10)&(d["c"]>sma50)&(pos.shift(1)<=0.25)&(pos>=0.75)
    w=pd.DataFrame(0.0,index=P.index,columns=["SPY","CASH"])
    i=0; trades=0
    idx=list(P.index)
    while i<len(P)-6:
        if setup.iloc[i] and d["c"].iloc[i+1]>d["h"].iloc[i]:
            entry=i+1; stop=d["l"].iloc[i]; trades+=1
            exit_i=min(entry+5,len(P)-1)
            for j in range(entry+1,min(entry+6,len(P))):
                if d["c"].iloc[j]<stop: exit_i=j; break
            w.iloc[entry:exit_i,0]=1.0  # decision close entry..exit-1 earns next days
            i=exit_i+1
        else: i+=1
    w=w[w.index>="2006-01-01"]; w["CASH"]=1-w["SPY"]
    outs={}
    for bps in (5,10,20):
        s,turn,legs=strat_daily(P,w,cost_bps=bps); outs[bps]=(s,turn,legs)
    s,turn,legs=outs[5]; spy=R["SPY"].reindex(s.index)
    print("cooper trades",trades)
    return finish_run("cooper180",s,spy,"D",trades*2,turn/(len(s)/252),{b:outs[b][0] for b in (10,20)})

def adx(d,n=14):
    up=d["h"].diff(); dn=-d["l"].diff()
    plus=np.where((up>dn)&(up>0),up,0.0); minus=np.where((dn>up)&(dn>0),dn,0.0)
    tr=pd.concat([d["h"]-d["l"],(d["h"]-d["c"].shift()).abs(),(d["l"]-d["c"].shift()).abs()],axis=1).max(axis=1)
    atr=tr.ewm(alpha=1/n,adjust=False).mean()
    pdi=100*pd.Series(plus,index=d.index).ewm(alpha=1/n,adjust=False).mean()/atr
    mdi=100*pd.Series(minus,index=d.index).ewm(alpha=1/n,adjust=False).mean()/atr
    dx=100*(pdi-mdi).abs()/(pdi+mdi)
    return dx.ewm(alpha=1/n,adjust=False).mean(),pdi,mdi

def holygrail():
    sect="XLK XLF XLE XLV XLY XLP XLI XLB XLU".split()
    w=pd.DataFrame(0.0,index=P.index,columns=sect+["CASH"]); trades=0
    for t in sect:
        d=ohlc(t); a,pdi,mdi=adx(d); ema=d["c"].ewm(span=20,adjust=False).mean()
        touch=(a>30)&(pdi>mdi)&(d["l"]<=ema)&(d["c"].shift(1)>ema)
        i=30
        while i<len(P)-2:
            if touch.iloc[i] and d["c"].iloc[i+1]>d["h"].iloc[i]:
                entry=i+1; stop=min(d["l"].iloc[i],d["l"].iloc[i-1])
                target=d["h"].iloc[max(0,i-20):i+1].max(); trades+=1
                exit_i=min(entry+20,len(P)-1)
                for j in range(entry+1,min(entry+21,len(P))):
                    if d["c"].iloc[j]<stop or d["c"].iloc[j]>=target: exit_i=j; break
                w.iloc[entry:exit_i,w.columns.get_loc(t)]=1/9
                i=exit_i+1
            else: i+=1
    w=w[w.index>="2006-01-01"]; w["CASH"]=(1-w[sect].sum(axis=1)).clip(lower=0)
    outs={}
    for bps in (5,10,20):
        s,turn,legs=strat_daily(P,w,cost_bps=bps); outs[bps]=(s,turn,legs)
    s,turn,legs=outs[5]; spy=R["SPY"].reindex(s.index)
    print("holygrail trades",trades)
    return finish_run("holygrail",s,spy,"D",trades*2,turn/(len(s)/252),{b:outs[b][0] for b in (10,20)})

if __name__=="__main__":
    import sys
    fns={"ah1":ah1,"ah2":ah2,"rssb":rssb,"cooper180":cooper,"holygrail":holygrail}
    for n in (sys.argv[1:] or list(fns)): fns[n]()
