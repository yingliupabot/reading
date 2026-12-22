"""Batch4 r821 Concretum factor momentum (French VW deciles). PRE_REGISTER_batch3.md r821 section."""
import numpy as np, pandas as pd, requests, zipfile, io, os
import common_bt as cb, yahoo_fetch, factors
FACTORS=[
 ("Size","Portfolios_Formed_on_ME","Lo"),("Value","Portfolios_Formed_on_BE-ME","Hi"),
 ("Profitability","Portfolios_Formed_on_OP","Hi"),("Investment","Portfolios_Formed_on_INV","Lo"),
 ("Momentum","10_Portfolios_Prior_12_2","Hi"),("STRev","10_Portfolios_Prior_1_0","Lo"),
 ("LTRev","10_Portfolios_Prior_60_13","Lo"),("EP","Portfolios_Formed_on_E-P","Hi"),
 ("CFP","Portfolios_Formed_on_CF-P","Hi"),("DP","Portfolios_Formed_on_D-P","Hi"),
 ("Accruals","Portfolios_Formed_on_AC","Lo"),("Beta","Portfolios_Formed_on_BETA","Lo"),
 ("NetShareIssues","Portfolios_Formed_on_NI","Lo"),("Variance","Portfolios_Formed_on_VAR","Lo"),
 ("ResidVariance","Portfolios_Formed_on_RESVAR","Lo")]
def load_french(name):
    cache=f"_work/french_{name}.csv"
    if os.path.exists(cache): txt=open(cache).read()
    else:
        u=f"https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/{name}_CSV.zip"
        r=requests.get(u,timeout=60,headers={"User-Agent":"Mozilla/5.0"}); r.raise_for_status()
        z=zipfile.ZipFile(io.BytesIO(r.content)); txt=z.read(z.namelist()[0]).decode(errors="ignore")
        open(cache,"w").write(txt)
    lines=txt.splitlines(); start=None
    for i,l in enumerate(lines):
        if "Value Weight Returns -- Monthly" in l or "Value Weighted Returns -- Monthly" in l:
            start=i; break
    assert start is not None, name
    header=[h.strip() for h in lines[start+1].split(",")]
    lo_idx=header.index("Lo 10") if "Lo 10" in header else 1; hi_idx=header.index("Hi 10") if "Hi 10" in header else len(header)-1
    rows={}
    for l in lines[start+2:]:
        parts=[p.strip() for p in l.split(",")]
        if len(parts)<len(header) or not parts[0].isdigit() or len(parts[0])!=6:
            if rows: break
            else: continue
        try:
            lo=float(parts[lo_idx]); hi=float(parts[hi_idx])
        except: continue
        if lo<=-99 or hi<=-99: continue
        rows[pd.Period(parts[0],freq="M")]=(lo/100,hi/100)
    s=pd.DataFrame(rows,index=["Lo","Hi"]).T.sort_index()
    print(name,s.index[0],s.index[-1],len(s))
    return s

legs={}; 
for label,name,longside in FACTORS:
    df=load_french(name)
    long_r=df[longside]; short_r=df["Hi" if longside=="Lo" else "Lo"]
    legs[label]=(long_r,short_r)
# vol weights lagged
def volw(r):
    std=np.log1p(r).rolling(12).std()*np.sqrt(12)
    return (0.20/std).clip(upper=2.0).shift(1)
factor_ret={}; gross_long_w={}; gross_short_w={}
for label,(lr,sr) in legs.items():
    wl,ws=volw(lr),volw(sr)
    factor_ret[label]=wl*lr-ws*sr
    gross_long_w[label]=wl; gross_short_w[label]=ws
F=pd.DataFrame(factor_ret).dropna()
print("factor months",F.index[0],F.index[-1],len(F))
print("factor sharpe ann", (F.mean()/F.std()*np.sqrt(12)).round(2).to_dict())
# signal 12m cumulative factor return prior month
mom=(1+F).rolling(12).apply(np.prod,raw=True)-1
spy_p=yahoo_fetch.fetch("SPY",start="2005-01-01")["Close"]
spy_m=spy_p.resample("M").last().pct_change(); spy_m.index=spy_m.index.to_period("M")
# RF monthly
dates_all=[p.end_time.date() for p in F.index]
loaded=factors.load_factors("M",cache_dir=cb.WORK)
fac,filled=factors.factors_for_periods(dates_all,loaded)
rf=pd.Series(fac["RF"],index=F.index)
strat={5:[],10:[],20:[]}; months=[]; turnovers=[]; prev_alloc=pd.Series(0.0,index=F.columns)
for i in range(12,len(F)):
    m=F.index[i]
    if m<pd.Period("2006-01","M") or m>pd.Period("2026-11","M"): continue
    signal=mom.iloc[i-1].dropna()
    if len(signal)<15: continue
    top=signal.nlargest(3).index; bot=signal.nsmallest(3).index
    alloc=pd.Series(0.0,index=F.columns); alloc[top]=1/3; alloc[bot]=-1/3
    gross_long=sum((1/3)*gross_long_w[t].loc[m] for t in top)+sum((1/3)*gross_short_w[t].loc[m] for t in bot)
    gross_short=sum((1/3)*gross_short_w[t].loc[m] for t in top)+sum((1/3)*gross_long_w[t].loc[m] for t in bot)
    cash=max(0.0,1-gross_long)
    base=float((alloc*F.loc[m]).sum())+cash*rf.loc[m]-gross_short*0.005/12
    turn=float((alloc-prev_alloc).abs().sum()*2); turnovers.append(turn); prev_alloc=alloc
    months.append(m)
    for b in strat: strat[b].append(base-turn*b/10000)
strat={b:pd.Series(v,index=months) for b,v in strat.items()}
spy=spy_m.reindex(months)
print("months",len(months),months[0],months[-1],"turnover/yr",np.mean(turnovers)*12)
bear=cb.bear_mask_monthly(spy_p,list(months))
out=cb.run_gate(strat[5],spy,freq="M",strat_by_cost={10:strat[10],20:strat[20]},
                turnover_per_year=float(np.mean(turnovers)*12),bear=bear,has_short=True)
out=cb.add_bear(out,strat[5],spy,bear); out["legs"]=int(len(months)*6)
out["cash_convention"]="CASH=max(0,1-gross long stock weight)"; out["turnover_per_year"]=float(np.mean(turnovers)*12)
cb.summarize(out); cb.write_results("results_r821.json",out,{"id":"r821-concretum-factor-momentum","trials":2,"relatives":[]})
