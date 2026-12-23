"""Rescues r860b, r854b. See PRE_REGISTER_rescue.md"""
import numpy as np, pandas as pd
import common_bt as cb, bt_helpers as bh

import io, zipfile, urllib.request
def kf_csv(name):
    url="https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/%s_CSV.zip"%name
    data=urllib.request.urlopen(url,timeout=60).read()
    z=zipfile.ZipFile(io.BytesIO(data)); txt=z.read(z.namelist()[0]).decode("utf-8","ignore")
    lines=txt.splitlines(); start=next(i for i,l in enumerate(lines) if l.startswith(","))
    rows=[]
    for l in lines[start+1:]:
        p=[x.strip() for x in l.split(",")]
        if len(p)<2 or not p[0].isdigit() or len(p[0])!=6:
            if rows: break
            continue
        rows.append(p)
    header=[h.strip() for h in lines[start].split(",")[1:]]
    df=pd.DataFrame(rows,columns=["ym"]+header[:len(rows[0])-1])
    df.index=pd.PeriodIndex(pd.to_datetime(df["ym"],format="%Y%m"),freq="M")
    return df.drop(columns=["ym"]).apply(pd.to_numeric,errors="coerce")/100.0
panel_spy=cb.load_panel(["SPY"],start="2005-01-01",end="2026-12-23")
spy_m=cb.to_monthly(panel_spy["SPY"].pct_change().dropna())


# r854b long-only top5 industries
ind = kf_csv("49_Industry_Portfolios")
ls_vals, to_vals, months = [], [], []
prev_w = pd.Series(0.0, index=ind.columns)
for i in range(1, len(ind)):
    prev = ind.iloc[i-1].dropna()
    if len(prev) < 20: continue
    top = prev.nlargest(5).index
    w = pd.Series(0.0, index=ind.columns); w[top] = 0.2
    ls_vals.append((w*ind.iloc[i].fillna(0)).sum()); months.append(ind.index[i])
    to_vals.append((w-prev_w).abs().sum()); prev_w = w
ls = pd.Series(ls_vals, index=pd.PeriodIndex(months, freq="M"))
to = pd.Series(to_vals, index=ls.index)
ls = ls.loc["2006-01":"2026-10"]; idx = ls.index.intersection(spy_m.index)
ls, spy = ls.loc[idx], spy_m.loc[idx]
strat = {bps: ls - to.reindex(idx).fillna(1)*bps/10000 for bps in (5,10,20)}
bear = cb.bear_mask_monthly(panel_spy["SPY"], list(idx))
tpy = float(to.reindex(idx).mean()*12)
out = cb.run_gate(strat[5], spy, freq="M", strat_by_cost={10:strat[10],20:strat[20]},
                  turnover_per_year=tpy, bear=bear, has_short=False)
out = cb.add_bear(out, strat[5], spy, bear)
out["legs"] = int(5*len(idx)); out["cash_convention"] = "CASH=max(0,1-long)=0"
out["turnover_per_year"] = tpy
print("\n=== r854b"); cb.summarize(out)
cb.write_results("results_r854b.json", out, {"id":"r854b","rule":"KF49 top5 long-only"})

# r860b fixed 10m
tickers = ["SPY","VXF","EFA","AGG","BIL"]
panel = cb.load_panel(tickers, start="2005-01-01", end="2026-12-23")
me = panel.resample("M").last()
dec_dates = panel.groupby(panel.index.to_period("M")).apply(lambda x: x.index[-1])
decisions = []
for per, d in dec_dates.items():
    if d < pd.Timestamp("2007-06-01"): continue
    cur_idx = me.index[me.index.to_period("M")==per]
    past_idx = me.index[me.index.to_period("M")==(per-10)]
    if len(cur_idx)==0 or len(past_idx)==0: continue
    cur, past = me.loc[cur_idx[0]], me.loc[past_idx[0]]
    mom = {t: cur[t]/past[t]-1 for t in ["SPY","VXF","EFA","AGG"] if pd.notna(cur[t]) and pd.notna(past[t])}
    if len(mom) < 4: continue
    best = max(mom, key=mom.get)
    decisions.append((d, {best:1.0} if mom[best]>0 else {}))
W = pd.DataFrame(0.0, index=[d for d,_ in decisions], columns=tickers+["CASH"])
for d,w in decisions:
    for k,v in w.items(): W.loc[d,k]=v
    W.loc[d,"CASH"] = max(0.0, 1-sum(w.values()))
bh.finish_monthly("r860b", panel, W, {"id":"r860b","rule":"fixed 10m momentum top1 ablation"})
