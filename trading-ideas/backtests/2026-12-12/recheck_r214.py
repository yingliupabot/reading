"""Independent recheck of r214 (no gate.py/common_bt import).
Fresh Yahoo pull, own selection code, statsmodels OLS+HAC for alpha t."""
import itertools, json
import numpy as np, pandas as pd
import statsmodels.api as sm
import yfinance as yf

POOL = ["SPY","QQQ","IWM","VNQ","IEF","TLT","EFA","EEM","DBC","GLD"]
tickers = POOL + ["TIP","BIL"]
df = yf.download(tickers, start="2005-01-01", end="2026-12-01", auto_adjust=False, progress=False)
px = df["Adj Close"]; px.columns = [str(c) for c in px.columns]
me = px.resample("ME").last(); dret = px.pct_change()
def mom(t, m, ns): return np.mean([me[t][m]/me[t].shift(n)[m]-1 for n in ns])
rows = {}
for m in [m for m in me.index if pd.Timestamp("2008-05-31") <= m <= pd.Timestamp("2026-10-31")]:
    tip = sum(me["TIP"][m]/me["TIP"].shift(n)[m]-1 for n in (1,3,6,12))
    if tip <= 0:
        s = {t: sum(me[t][m]/me[t].shift(n)[m]-1 for n in (1,3,6,12)) for t in ("IEF","BIL")}
        w = {max(s, key=s.get): 1.0}
    else:
        bil = mom("BIL", m, (3,6,12))
        qual = [t for t in sorted(POOL, key=lambda t: mom(t,m,(3,6,12)), reverse=True)
                if mom(t,m,(3,6,12)) > bil][:5]
        if len(qual) >= 3:
            ei = px.index.searchsorted(m, side="right")-1
            win = px.index[ei-251:ei+1]
            best = min(itertools.combinations(qual,3),
                       key=lambda c: (dret[list(c)].loc[win].corr().values.sum()-3)/6)
            w = {t: 1/3 for t in best}
        elif qual:
            w = {t: 1/3 for t in qual}; w["BIL"] = 1-len(qual)/3
        else:
            w = {"BIL": 1.0}
    rows[m] = w
W = pd.DataFrame(rows).T.fillna(0.0)
# monthly strat returns: weights at month-end m earn month m+1, cost 5bps*sum|dw|
mret = me.pct_change()
strat, prev = {}, pd.Series(0.0, index=W.columns)
for m in W.index:
    nxt = m + pd.offsets.MonthEnd(1)
    if nxt not in mret.index: continue
    r = float((W.loc[m] * mret.loc[nxt].reindex(W.columns).fillna(0)).sum())
    r -= float((W.loc[m]-prev).abs().sum()) * 0.0005
    strat[nxt] = r; prev = W.loc[m]
strat = pd.Series(strat).sort_index()
spy = mret["SPY"].reindex(strat.index)
# RF monthly from Ken French via factors cache file in _work (raw csv parse)
import glob
rf = None
for f in glob.glob("_work/*[Ff]actors*.csv") + glob.glob("_work/factors_cache/*"):
    print("rf candidate", f)
# fallback: read FF monthly zip directly
import io, urllib.request, zipfile
raw = urllib.request.urlopen(urllib.request.Request(
    "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_5_Factors_2x3_CSV.zip",
    headers={"User-Agent":"Mozilla/5.0"}), timeout=60).read()
txt = zipfile.ZipFile(io.BytesIO(raw)).read(zipfile.ZipFile(io.BytesIO(raw)).namelist()[0]).decode("latin-1")
rfmap = {}
for line in txt.splitlines():
    p = [x.strip() for x in line.split(",")]
    if len(p) == 7 and p[0].isdigit() and len(p[0]) == 6:
        rfmap[pd.Period(p[0], freq="M")] = float(p[6])/100
rf = pd.Series([rfmap.get(pd.Period(d, freq="M"), np.nan) for d in strat.index], index=strat.index)
rf = rf.ffill()
print("months", len(strat), strat.index[0], strat.index[-1], "rf filled", int(rf.isna().sum()))
def alpha(y, x):
    X = sm.add_constant(x.values)
    ols = sm.OLS(y.values, X).fit()
    lag = int(np.floor(4*(len(y)/100)**(2/9)))
    hac = sm.OLS(y.values, X).fit(cov_type="HAC", cov_kwds={"maxlags": lag})
    return {"alpha_ann": float(ols.params[0]*12), "beta": float(ols.params[1]),
            "t_ols": float(ols.tvalues[0]), "t_nw": float(hac.tvalues[0])}
y, x = strat-rf, spy-rf
full = alpha(y, x); split = int(len(y)*0.7); ho = alpha(y.iloc[split:], x.iloc[split:])
sharpe = lambda r: float(r.mean()/r.std(ddof=1)*np.sqrt(12))
out = {"full": full, "holdout": ho, "split": split,
       "sharpe_full": sharpe(strat), "spy_sharpe_full": sharpe(spy),
       "cum_strat": float(np.prod(1+strat)-1), "cum_spy": float(np.prod(1+spy)-1)}
print(json.dumps(out, indent=1))
json.dump(out, open("recheck_r214.json","w"), indent=1)
main = json.load(open("results_r214.json"))
print("main t", main["full"]["t_gate"], "alpha_ann", main["full"]["alpha_annual"],
      "ho t", main["holdout"]["t_gate"], "sharpe", main["segments"]["full"]["sharpe"])
