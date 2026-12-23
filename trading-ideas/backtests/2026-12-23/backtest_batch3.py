"""Batch3 r864-r866, r868. See PRE_REGISTER_batch3.md (r867 EIA 403 -> backlog)"""
import io, urllib.request, zipfile
import numpy as np, pandas as pd
import common_bt as cb, bt_helpers as bh, yahoo_fetch

# r864 VIX9D/VIX
def cboe(name):
    url = "https://cdn.cboe.com/api/global/us_indices/daily_prices/%s_History.csv" % name
    txt = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0"}), timeout=30).read().decode()
    df = pd.read_csv(io.StringIO(txt), parse_dates=["DATE"])
    s = df.set_index("DATE")["CLOSE"].sort_index()
    print(name, len(s), s.index[0].date(), s.index[-1].date())
    return s
v9 = cboe("VIX9D"); vix = cboe("VIX")
ratio = (v9 / vix).dropna()
panel = cb.load_panel(["SPY","SHY"], start="2005-01-01", end="2026-12-23")
W = pd.DataFrame(0.0, index=ratio.index, columns=["SPY","SHY","CASH"])
W.loc[ratio <= 1.05, "SPY"] = 1.0
W.loc[ratio > 1.05, "SHY"] = 1.0
W = W[W.index >= "2011-01-04"]
print("r864 decisions", len(W), "SHY days", int((W.SHY>0).sum()))
bh.finish_daily("r864", panel, W, {"id":"r864","rule":"VIX9D/VIX<=1.05 SPY else SHY"})

# r865 gap fade intraday
spy = yahoo_fetch.fetch("SPY")
spy = spy.loc["2005-12-01":"2026-12-22"].copy()
spy["gap"] = spy["Open"] / spy["Close"].shift(1) - 1
spy["sigma"] = spy["gap"].rolling(20).std().shift(1)
spy["intra"] = spy["Close"] / spy["Open"] - 1
spy = spy.loc["2006-01-01":].dropna(subset=["gap","sigma","intra"])
rf = cb.rf_series(spy.index)
def strat_gap(bps):
    r = rf.copy()
    long_m = spy["gap"] < -spy["sigma"]; short_m = spy["gap"] > spy["sigma"]
    r[long_m] = spy.loc[long_m, "intra"] - 2*bps/10000
    r[short_m] = -spy.loc[short_m, "intra"] - 2*bps/10000 - 0.005/252
    return r, int(long_m.sum()), int(short_m.sum())
strat = {}; nl = ns = 0
for bps in (5,10,20):
    strat[bps], nl, ns = strat_gap(bps)
spy_d = spy["Close"].pct_change()
# align: first day spy_d nan
idx = strat[5].index[1:]
strat = {k: v.loc[idx] for k,v in strat.items()}; spy_r = spy_d.loc[idx]
bear = cb.bear_mask_daily(panel["SPY"], idx)
out = cb.run_gate(strat[5], spy_r, freq="D", strat_by_cost={10:strat[10],20:strat[20]},
                  turnover_per_year=(nl+ns)*2/(len(idx)/252), bear=bear, has_short=True)
out = cb.add_bear(out, strat[5], spy_r, bear)
out["legs"] = int((nl+ns)*2); out["cash_convention"] = "CASH=max(0,1-long); flat days earn RF, short rebate 0"
out["turnover_per_year"] = float((nl+ns)*2/(len(idx)/252))
print("\n=== r865 triggers long", nl, "short", ns); cb.summarize(out)
cb.write_results("results_r865.json", out, {"id":"r865","long_triggers":nl,"short_triggers":ns})

# r866 PAL pairs weekly
pairs = [("MDY","IEI"),("IJR","IEF"),("QQQ","MBB"),("GLD","TLT")]
tickers = [t for p in pairs for t in p] + ["SPY"]
panel6 = cb.load_panel(tickers, start="2005-01-01", end="2026-12-23")
weekly = panel6.resample("W-FRI").last()
# decision dates: last trading day <= each Friday
decisions = []
state = [None]*4
for fri in weekly.index:
    days = panel6.index[panel6.index <= fri]
    if len(days)==0: continue
    d = days[-1]
    w = {}
    ok = True
    for i,(num,den) in enumerate(pairs):
        ratio_s = (weekly[num]/weekly[den]).loc[:fri].dropna()
        if len(ratio_s) < 3: ok=False; break
        sm = ratio_s.rolling(2).mean()
        roc = sm.iloc[-1]/sm.iloc[-2]-1
        if roc > 0.04: state[i] = num
        elif roc < -0.04: state[i] = den
        if state[i]: w[state[i]] = w.get(state[i],0)+0.25
    if ok and w:
        decisions.append((d,w))
W = pd.DataFrame(0.0, index=[d for d,_ in decisions], columns=tickers+["CASH"])
for d,w in decisions:
    for k,v in w.items(): W.loc[d,k]=v
    W.loc[d,"CASH"]=max(0.0,1-sum(w.values()))
W = W[~W.index.duplicated(keep="last")]
print("r866 decisions", len(W), W.index[0], W.index[-1])
bh.finish_daily("r866", panel6, W, {"id":"r866","rule":"PAL 4 pairs SMA2 ROC +-4% weekly (SMA2 adaptation)"})

# r868 BTC/ETH leader laggard, Binance Vision spot daily klines monthly zips
def binance_daily(symbol):
    frames=[]
    for year in range(2017,2027):
        for month in range(1,13):
            if year==2026 and month>11: continue
            url=f"https://data.binance.vision/data/spot/monthly/klines/{symbol}/1d/{symbol}-1d-{year}-{month:02d}.zip"
            try:
                data=urllib.request.urlopen(url,timeout=30).read()
            except Exception as e:
                print(symbol,year,month,"skip",e); continue
            z=zipfile.ZipFile(io.BytesIO(data))
            txt=z.read(z.namelist()[0]).decode()
            rows=[l.split(",") for l in txt.strip().splitlines() if l and l[0].isdigit()]
            for r in rows:
                ts=int(r[0])
                if ts>10**14: ts//=1000
                frames.append((pd.to_datetime(ts,unit="ms"),float(r[4])))
    s=pd.Series(dict(frames)).sort_index()
    s=s[~s.index.duplicated(keep="last")]
    print(symbol,len(s),s.index[0],s.index[-1])
    return s
btc=binance_daily("BTCUSDT"); eth=binance_daily("ETHUSDT")
px=pd.DataFrame({"BTC":btc,"ETH":eth}).dropna()
px=px.loc[:"2026-12-22"]
print("px",px.shape,px.index[0],px.index[-1])
# daily weights decision at close t applied t+1 via strat_daily-like manual
rets=px.pct_change()
logret40=np.log(px/px.shift(40))
smas={n:px.rolling(n).mean() for n in (35,40,45,50)}
vol30=rets.rolling(30).std()*np.sqrt(365)
weights=pd.DataFrame(0.0,index=px.index,columns=["BTC","ETH"])
for i in range(len(px)):
    if i<50: continue
    lr=logret40.iloc[i]
    if lr.isna().any(): continue
    leader=lr.idxmax(); laggard=lr.idxmin()
    vote_long=sum(1 for n in (35,40,45,50) if px[leader].iloc[i]>smas[n][leader].iloc[i])/4
    vote_short=sum(1 for n in (35,40,45,50) if px[laggard].iloc[i]<smas[n][laggard].iloc[i])/4
    wl=vote_long*min(0.40/vol30[leader].iloc[i],2) if vol30[leader].iloc[i]>0 else 0
    ws=vote_short*min(0.40/vol30[laggard].iloc[i],2) if vol30[laggard].iloc[i]>0 else 0
    gross=wl+ws
    if gross>2.9: wl*=2.9/gross; ws*=2.9/gross
    weights.loc[px.index[i],leader]=wl
    weights.loc[px.index[i],laggard]=-ws
# strategy daily returns: weight t-1 applied day t, cash=max(0,1-long) earns RF, cost on |dw|
panel_spy=cb.load_panel(["SPY"],start="2005-01-01",end="2026-12-23")
spy_d=panel_spy["SPY"].pct_change()
def strat_crypto(bps):
    w=weights.shift(1)
    long_w=w.clip(lower=0).sum(axis=1)
    cash=(1-long_w).clip(lower=0)
    rf_s=cb.rf_series(px.index)
    r=(w*rets).sum(axis=1)+cash*rf_s
    dw=weights.diff().abs().sum(axis=1).shift(1).fillna(0)
    r=r-dw*bps/10000
    short_w=(-w.clip(upper=0).sum(axis=1))
    r=r-short_w*0.005/365
    return r
strat={bps:strat_crypto(bps) for bps in (5,10,20)}
# align to SPY trading days (crypto trades weekends; gate vs SPY daily -> use SPY days, strat return that calendar day)
idx=spy_d.index.intersection(strat[5].index)
idx=idx[idx>=px.index[60]]
strat={k:v.loc[idx] for k,v in strat.items()}; spy_r=spy_d.loc[idx]
bear=cb.bear_mask_daily(panel_spy["SPY"],idx)
turn=float(weights.diff().abs().sum(axis=1).loc[idx].sum()/(len(idx)/252))
out=cb.run_gate(strat[5],spy_r,freq="D",strat_by_cost={10:strat[10],20:strat[20]},
                turnover_per_year=turn,bear=bear,has_short=True)
out=cb.add_bear(out,strat[5],spy_r,bear)
out["legs"]=int((weights.diff().abs()>1e-9).sum().sum())
out["cash_convention"]="CASH=max(0,1-long); spot adaptation, no funding, short borrow 0.5%/yr"
out["turnover_per_year"]=turn
print("\n=== r868 days",len(idx),"turnover/yr",turn); cb.summarize(out)
cb.write_results("results_r868.json",out,{"id":"r868","rule":"BTC/ETH leader laggard spot adaptation"})
