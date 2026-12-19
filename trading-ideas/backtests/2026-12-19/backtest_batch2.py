"""Batch2 backlog unlock: r614 MAP Trend, r615 Efficiente adapted, r673 QC efficiency,
r436 Graham index CN. See PRE_REGISTER_batch2.md (frozen 2026-12-19)."""
import numpy as np, pandas as pd
from scipy.optimize import minimize
import common_bt as cb
from bt_helpers import month_ends, finish_monthly, finish_daily

# ---------- r614 MAP Trend ----------
# ticker: (cap, risk_budget, asset_class, smoothing)
MAP = {
 "SPY":(.25,11,"eq",1),"QQQ":(.25,11,"eq",1),"IWM":(.25,11,"eq",1),
 "EFA":(.05,2,"eq",1),"EEM":(.05,2,"eq",1),
 "USMV":(.05,2,"eq",2),"IBB":(.05,2,"eq",2),"DVY":(.03,1,"eq",2),
 "TLT":(.25,11,"fi",2),"IEF":(.25,11,"fi",2),"HYG":(.25,11,"fi",2),
 "LQD":(.05,2,"fi",2),"AGG":(.05,2,"fi",2),
 "TIP":(.05,2,"fi",3),"EMB":(.05,2,"fi",3),"PFF":(.03,1,"fi",3),
 "GLD":(.10,4,"alt",1),"USO":(.10,4,"alt",1),"VNQ":(.10,4,"alt",1),"UUP":(.10,4,"alt",1),
}
PARAMS = {"eq":(1,200,5), "fi":(5,20,1), "alt":(5,200,5)}  # ema short, ema long, spot lag
tickers = list(MAP) + ["SHY"]
panel = cb.load_panel(tickers, start="2005-01-01", end="2026-12-19")
px = panel[tickers]
dret = px.pct_change()
vol252 = dret.rolling(252).std() * np.sqrt(252)
count = px.notna().cumsum()

signals = {}
for t,(cap,rb,cls,sm) in MAP.items():
    s,l,lag = PARAMS[cls]
    ema_s = px[t].ewm(span=s, adjust=False).mean()
    ema_l = px[t].ewm(span=l, adjust=False).mean()
    spot = px[t].shift(lag)
    sig = np.where((spot>ema_s)&(spot>ema_l), 1.0,
          np.where((spot<ema_s)&(spot<ema_l), 0.0, 0.5))
    sig = pd.Series(sig, index=px.index)
    if sm > 1: sig = sig.rolling(sm).mean()
    signals[t] = sig
SIG = pd.DataFrame(signals)

rows = {}; prev = pd.Series(0.0, index=tickers)
dates = [d for d in px.index if d >= pd.Timestamp("2007-03-01")]
for d in dates:
    active = [t for t in MAP if count.loc[d,t] >= 260 and np.isfinite(vol252.loc[d,t]) and vol252.loc[d,t]>0]
    if len(active) < 10: continue
    base = pd.Series({t: MAP[t][1]/vol252.loc[d,t] for t in active})
    base = base/base.sum()
    w = base * SIG.loc[d, active]
    w = pd.Series({t: min(w[t], MAP[t][0]) for t in active})
    # vol target 5%: portfolio vol estimate max(30,60d) using trailing returns of w
    hist = dret.loc[:d, active].tail(60).fillna(0)
    pv = []
    for n in (30,60):
        r = hist.tail(n).values @ w.values
        pv.append(r.std(ddof=1)*np.sqrt(252) if len(r)>5 else np.nan)
    pvol = np.nanmax(pv)
    if pvol > 0:
        scale = min(0.05/pvol, 1.25/max(w.sum(),1e-9)) if w.sum()>0 else 0
        w = w*scale
        w = pd.Series({t: min(w[t], MAP[t][0]) for t in active})
    full = pd.Series(0.0, index=tickers)
    full.update(w)
    full["SHY"] = max(0.0, 1.0 - w.sum())
    # daily trading limit cap/3 per ETF (SHY exempt)
    for t in MAP:
        lim = MAP[t][0]/3
        full[t] = prev[t] + np.clip(full[t]-prev[t], -lim, lim)
    full["SHY"] = max(0.0, 1.0 - full.drop("SHY").sum())
    rows[d] = full; prev = full
W = pd.DataFrame(rows).T.fillna(0)
print("r614 weights", W.shape, W.index[0].date(), W.index[-1].date(),
      "avg SHY %.3f avg gross %.3f" % (W["SHY"].mean(), W.drop(columns=["SHY"]).sum(axis=1).mean()))
finish_daily("r614", panel, W, {"id":"r614","source":"MS MAP Trend Annex A",
                                "approx":"base corr adjustment omitted; SHY proxy for 2y Treasury"})

# ---------- r615 Efficiente adapted ----------
UNI = ["SPY","IWM","EFA","TLT","LQD","HYG","EEM","EMB","GSG","GLD","IYR","TIP"]
panel2 = cb.load_panel(UNI, start="2006-01-01", end="2026-12-19")
me = month_ends(panel2[UNI]); dret2 = panel2[UNI].pct_change()
rows = {}
for d in me.index:
    if d < pd.Timestamp("2008-07-01"): continue
    hist_m = me.loc[:d]
    if len(hist_m) < 7 or hist_m.tail(7).isna().any().any(): continue
    mu = np.array([hist_m[t].iloc[-1]/hist_m[t].iloc[-7]-1 for t in UNI])  # 6m return
    dr = dret2.loc[:d].tail(126).dropna()
    if len(dr) < 100: continue
    Sig = np.cov(dr[UNI].values.T)*252
    cons = [{"type":"ineq","fun":lambda w: 0.05**2 - w@Sig@w},
            {"type":"ineq","fun":lambda w: 1-w.sum()}]
    best=None
    for x0 in [np.zeros(12), np.ones(12)/24]:
        r = minimize(lambda w: -(mu@w), x0, bounds=[(0,0.25)]*12, constraints=cons, method="SLSQP")
        if r.success and (best is None or r.fun<best.fun-1e-10): best=r
    if best is None: continue
    w = pd.Series(np.clip(best.x,0,None), index=UNI)
    w["CASH"] = max(0.0, 1-w.sum())
    rows[d]=w
W2 = pd.DataFrame(rows).T.fillna(0)
print("r615 weights", W2.shape, W2.index[0].date(), W2.index[-1].date(), "avg cash %.3f"%W2["CASH"].mean())
p2 = panel2.copy(); p2["CASH"]=1.0
finish_monthly("r615", p2, W2, {"id":"r615","adapted":"caps 25% each, continuous opt; original concentration limits undisclosed"})

# ---------- r673 QC efficiency ratio ----------
GROUPS = [(["RSP","XLI","XLE","SMH"],2),(["GLD","DBC","IEF"],2),(["XLP","XLV"],1)]
BASE = {"GLD":.10,"SHY":.16,"XLP":.08,"XLV":.08,"IEF":.10}
UNI3 = ["RSP","XLI","XLE","SMH","GLD","DBC","IEF","XLP","XLV","SHY","SPY"]
panel3 = cb.load_panel(UNI3, start="2005-06-01", end="2026-12-19")
px3 = panel3[UNI3]; dr3 = px3.pct_change()
ret120 = px3/px3.shift(120)-1
eff = ret120 / dr3.abs().rolling(120).sum()
rows={}; cur=None; cur_set=None; last_rebal=-999
idx = list(px3.index)
for i,d in enumerate(idx):
    if d < pd.Timestamp("2006-08-01"): continue
    e = eff.loc[d]; r = ret120.loc[d]
    if e.drop(labels=["SHY","SPY"]).isna().any(): continue
    sel=[]
    for group,k in GROUPS:
        cand = [t for t in group if r[t]>0]
        cand.sort(key=lambda t:-e[t])
        sel += cand[:k]
    if cur is None or (i-last_rebal>=21) or set(sel)!=cur_set:
        w = pd.Series(0.0, index=UNI3)
        for t,v in BASE.items(): w[t]+=v
        for t in sel: w[t]+=.10
        tot = w.drop(labels=["SPY"]).sum()
        if tot>0.98: w = w*(0.98/tot)
        w["CASH"]=max(0.0,1-w.drop(labels=["SPY"]).sum())
        cur=w; cur_set=set(sel); last_rebal=i
    rows[d]=cur
W3 = pd.DataFrame(rows).T.fillna(0)
print("r673 weights", W3.shape, W3.index[0].date(), W3.index[-1].date(), "avg cash %.3f"%W3["CASH"].mean())
p3 = panel3.copy(); p3["CASH"]=1.0
finish_daily("r673", p3, W3.drop(columns=["SPY"]), {"id":"r673","source":"QC shared backtest summary"})

# ---------- r436 Graham index CN ----------
panel4 = cb.load_panel(["510300.SS","511010.SS","SPY"], start="2012-01-01", end="2026-12-19")
pe = pd.read_csv("_work/csi300_pe.csv", parse_dates=["日期"])
pe = pe.set_index("日期")["滚动市盈率"].sort_index()
# month-end PE known after month end: shift to next month start (use from following month)
pe_m = pe.resample("M").last()
pe_eff = pe_m.shift(1)  # value dated month m applies during month m+1
yld = pd.read_csv("_work/cn_yield.csv", parse_dates=["日期"]).set_index("日期")["中国国债收益率10年"].sort_index()
cn = panel4[["510300.SS","511010.SS"]].dropna()
rows={}; cur_w=None; triggers=0
for d in cn.index:
    if d < pd.Timestamp("2013-04-01"): continue
    pe_now = pe_eff.asof(d)
    y_now = yld.asof(d)
    if not (np.isfinite(pe_now) and np.isfinite(y_now) and pe_now>0 and y_now>0): continue
    G = (1.0/pe_now)/(y_now/100.0)
    target = float(np.clip(G-1.0,0,1))
    if cur_w is None or abs(target-cur_w)>0.03:
        cur_w=target; triggers+=1
    rows[d]=pd.Series({"510300.SS":cur_w,"511010.SS":1-cur_w})
W4 = pd.DataFrame(rows).T
print("r436 weights", W4.shape, W4.index[0].date(), W4.index[-1].date(),
      "triggers",triggers,"avg stock w %.3f"%W4["510300.SS"].mean())
# SPY aligned by calendar date ffill onto CN trading days
spy_aligned = panel4["SPY"].reindex(cn.index, method="ffill")
p4 = cn.copy(); p4["SPY"]=spy_aligned
finish_daily("r436", p4, W4, {"id":"r436","triggers":triggers,
                              "note":"PE monthly lagged 1m; SPY ffill calendar align; buffer abs>3%"})
