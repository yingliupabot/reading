"""Batch3a: r681 KH-002, r682 GBP gate, r683 BTC/ETH votes, r684 income rotation,
r689 Taiwan rotation, r691 macro announcement days. PRE_REGISTER_batch3.md frozen 2026-12-19."""
import numpy as np, pandas as pd
import common_bt as cb
from bt_helpers import month_ends, finish_monthly, finish_daily

# ---------- r681 KH-002 ----------
UNI = ["TIP","SPY","EFA","EEM","VNQ","IEF","DBC","GLD","TLT","UUP"]
panel = cb.load_panel(UNI, start="2005-06-01", end="2026-12-19")
px = panel[UNI]; me = month_ends(px)
def mom13612w(t, d):
    hist = me[t].loc[:d].dropna()
    if len(hist) < 13: return np.nan
    r = {k: hist.iloc[-1]/hist.iloc[-1-k]-1 for k in (1,3,6,12)}
    return (12*r[1]+4*r[3]+2*r[6]+r[12])/19
rows = {}
fridays = [d for d in px.index if d.weekday() == 4 and d >= pd.Timestamp("2007-03-01")]
for d in fridays:
    me_hist = me.loc[:d]
    if len(me_hist) < 13: continue
    tip_ma12 = me_hist["TIP"].tail(12).mean()
    gate_open = (px.loc[d,"TIP"] > tip_ma12) and (mom13612w("TIP", d) > 0)
    w = pd.Series(0.0, index=UNI)
    if gate_open:
        scores = {}
        for t in ["SPY","EFA","EEM","VNQ","IEF","DBC","GLD"]:
            h = me_hist[t].dropna()
            scores[t] = h.iloc[-1]/h.iloc[-13]-1 if len(h) >= 13 else np.nan
        top4 = sorted(scores, key=lambda t: -scores[t])[:4]
        for t in top4: w[t] = 0.25
    else:
        sma10 = px["SPY"].loc[:d].tail(10).mean()
        w["TLT" if px.loc[d,"SPY"] > sma10 else "UUP"] = 1.0
    rows[d] = w
W = pd.DataFrame(rows).T.fillna(0)
print("r681", W.shape, W.index[0].date(), W.index[-1].date(), "avg", W.mean().round(3).to_dict())
finish_monthly("r681", panel, W, {"id":"r681","source":"Tactfolio KH-002 v2","trials":">=4 versions by author"})

# ---------- r682 GBP gate ----------
panel2 = cb.load_panel(["GBPUSD=X","SPY","^VIX"], start="2005-06-01", end="2026-12-19")
px2 = panel2.dropna()
sma21 = px2["SPY"].rolling(21).mean()
sig = ((px2["SPY"] < sma21) & (px2["^VIX"] < 40)).astype(float)
W2 = pd.DataFrame({"GBPUSD=X": sig, "CASH": 1-sig})
W2 = W2[W2.index >= "2006-01-01"]
print("r682 exposure %.3f entries %d" % (sig.mean(), int((sig.diff()==1).sum())))
p2 = px2.copy(); p2["CASH"] = 1.0
finish_daily("r682", p2, W2, {"id":"r682","source":"QS Intermarket 2026-12-03","note":"spot only, no rate differential"})

# ---------- r683 BTC/ETH two votes ----------
panel3 = cb.load_panel(["BTC-USD","ETH-USD","QQQ","SPY"], start="2014-01-01", end="2026-12-19")
px3 = panel3.copy()
px3[["QQQ","SPY"]] = px3[["QQQ","SPY"]].ffill()
px3 = px3.dropna(subset=["BTC-USD","ETH-USD"])
qqq_sma = panel3["QQQ"].dropna().rolling(200).mean()
rows = {}
for d in month_ends(px3[["BTC-USD"]]).index:
    hist = px3.loc[:d]
    if len(hist) < 210: continue
    q = qqq_sma.asof(d); qp = panel3["QQQ"].asof(d)
    if not np.isfinite(q): continue
    w = {}
    for coin in ("BTC-USD","ETH-USD"):
        sma = hist[coin].tail(200).mean()
        votes = (1 if qp > q else 0) + (1 if hist[coin].iloc[-1] > sma else 0)
        w[coin] = 0.25*votes
    w["CASH"] = 1 - sum(w.values())
    if d >= pd.Timestamp("2018-06-01"): rows[d] = pd.Series(w)
W3 = pd.DataFrame(rows).T.fillna(0)
print("r683", W3.shape, W3.index[0].date(), W3.index[-1].date(), "avg", W3.mean().round(3).to_dict())
p3 = px3.copy(); p3["CASH"] = 1.0
finish_monthly("r683", p3, W3, {"id":"r683","source":"open-familyoffice crypto-nasdaq-trend-two-votes","trials":2})

# ---------- r684 income ETF rotation ----------
UNI4 = ["PFF","CWB","AMLP","HYG","EMB","VNQ"]
panel4 = cb.load_panel(UNI4+["SPY"], start="2010-01-01", end="2026-12-19")
me4 = month_ends(panel4[UNI4])
rows = {}
for d in me4.index:
    h = me4.loc[:d]
    if len(h) < 7 or h.tail(7).isna().any().any(): continue
    scores = {t: h[t].iloc[-1]/h[t].iloc[-7]-1 for t in UNI4}
    top2 = sorted(scores, key=lambda t: -scores[t])[:2]
    w = pd.Series(0.0, index=UNI4)
    for t in top2: w[t] = 0.5
    rows[d] = w
W4 = pd.DataFrame(rows).T
print("r684", W4.shape, W4.index[0].date(), W4.index[-1].date())
finish_monthly("r684", panel4, W4, {"id":"r684","note":"hunter-assembled pool, 6m lookback fixed, one version"})

# ---------- r689 Taiwan rotation USD ----------
panel5 = cb.load_panel(["0056.TW","0050.TW","TWD=X","SPY"], start="2008-01-01", end="2026-12-19")
fx = panel5["TWD=X"].copy()
bad = (fx.pct_change().abs() > 0.03) | (fx < 20) | (fx > 45)  # Yahoo bad ticks 2011-10-25 etc
fx[bad] = np.nan; fx = fx.ffill()
def clean_px(s):
    # TW daily limit ~10%; >20% jump = Yahoo split-adjustment failure (0050 2014-01-02 -75%).
    # Rescale the pre-jump segment by the jump ratio so that day's return is ~0.
    s=s.copy().astype(float)
    r=s.pct_change()
    for d in r[r.abs()>0.20].index:
        s.loc[:d] = s.loc[:d] * (1+r.loc[d])
        s.loc[d] = s.loc[:d].iloc[-2] if len(s.loc[:d])>1 else s.loc[d]
    return s
usd = pd.DataFrame({t: clean_px(panel5[t])/fx for t in ("0056.TW","0050.TW")})
usd["SPY"] = panel5["SPY"]
me5 = month_ends(usd[["0056.TW","0050.TW"]])
rows = {}
for d in me5.index:
    h = me5.loc[:d]
    if len(h) < 13 or h.tail(13).isna().any().any(): continue
    s = {t: h[t].iloc[-1]/h[t].iloc[-13]-1 for t in me5.columns}
    best = max(s, key=s.get)
    w = pd.Series(0.0, index=me5.columns); w[best] = 1.0
    rows[d] = w
W5 = pd.DataFrame(rows).T
print("r689", W5.shape, W5.index[0].date(), W5.index[-1].date(), W5.mean().round(3).to_dict())
finish_monthly("r689", usd, W5, {"id":"r689","note":"USD-converted via TWD=X"})

# ---------- r691 macro announcement days ----------
panel6 = cb.load_panel(["SPY"], start="2009-06-01", end="2026-12-19")
spy = panel6["SPY"].dropna()
bls = pd.read_csv("_work/bls_release_dates.csv", parse_dates=["scheduled_date_et"])
ann = set(pd.to_datetime(bls[bls.status=="released"]["scheduled_date_et"]).dt.date)
fomc = set(pd.to_datetime(open("_work/fomc_dates.txt").read().split()).date)
ann |= fomc
# weight decided day before announcement: hold SPY on announcement day only
is_ann = pd.Series([d.date() in ann for d in spy.index], index=spy.index)
W6 = pd.DataFrame({"SPY": is_ann.shift(-1).fillna(False).astype(float)})
W6["CASH"] = 1 - W6["SPY"]
W6 = W6[(W6.index >= "2010-01-01")]
print("r691 announcement days in window", int(is_ann.loc["2010-01-01":].sum()),
      "entries", int((W6["SPY"].diff()==1).sum()))
p6 = panel6.copy(); p6["CASH"] = 1.0
finish_daily("r691", p6, W6, {"id":"r691","source":"Savor-Wilson; BLS dates via ZipLime HF calendar, FOMC via federalreserve.gov"})
