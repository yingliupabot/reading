"""Batch2 ETF monthly r860-r863. See PRE_REGISTER_batch2.md"""
import numpy as np, pandas as pd
import common_bt as cb, bt_helpers as bh, yahoo_fetch

def weights_frame(panel, cols, decisions):
    """decisions: list of (date, dict col->w)"""
    W = pd.DataFrame(0.0, index=[d for d,_ in decisions], columns=cols+["CASH"])
    for d, w in decisions:
        for k, v in w.items(): W.loc[d, k] = v
        W.loc[d, "CASH"] = max(0.0, 1 - sum(v for v in w.values() if v > 0))
    return W

# r860 VIX adaptive
tickers = ["SPY","VXF","EFA","AGG","BIL"]
panel = cb.load_panel(tickers, start="2005-01-01", end="2026-12-23")
vix = yahoo_fetch.fetch("^VIX")["Close"]
me = panel.resample("M").last()
# decision dates = actual last trading day of each month
dec_dates = panel.groupby(panel.index.to_period("M")).apply(lambda x: x.index[-1])
decisions = []
for per, d in dec_dates.items():
    if d < pd.Timestamp("2007-06-01"): continue
    v = vix.loc[:d].dropna()
    if len(v) < 40: continue
    sma40 = v.tail(40).mean(); sma20 = v.tail(20).mean()
    lb = 10 if sma40 <= 18 else (3 if sma20 < 32 else 1)
    # trailing return lb months: me at per vs per-lb
    try:
        cur = me.loc[per.end_time.normalize() if False else me.index[me.index.to_period("M")==per][0]]
    except Exception:
        continue
    past_idx = me.index[me.index.to_period("M") == (per - lb)]
    if len(past_idx)==0: continue
    past = me.loc[past_idx[0]]
    mom = {t: cur[t]/past[t]-1 for t in ["SPY","VXF","EFA","AGG"] if pd.notna(cur[t]) and pd.notna(past[t])}
    if len(mom) < 4: continue
    best = max(mom, key=mom.get)
    w = {best: 1.0} if mom[best] > 0 else {}
    decisions.append((d, w))
W = weights_frame(panel, tickers, decisions)
print("r860 decisions", len(W), W.index[0], W.index[-1])
bh.finish_monthly("r860", panel, W, {"id":"r860","rule":"VIX adaptive momentum top1"})

# r861 timing luck
pool = ["DBC","EEM","EWJ","GLD","ICF","IEF","IEV","RWX","TLT","VTI","SPY"]
panel2 = cb.load_panel(pool, start="2005-01-01", end="2026-12-23")
assets = pool[:-1]
dec_dates2 = panel2.groupby(panel2.index.to_period("M")).apply(lambda x: x.index[-1])
# three subportfolios: offset k rebalances in months where (month_index %3)==k
# month counter from first decision month
periods = list(dec_dates2.index)
sub_w = [dict() for _ in range(3)]  # current weights per sub
decisions = []
for mi, per in enumerate(periods):
    d = dec_dates2[per]
    if d < pd.Timestamp("2006-10-01"): continue
    # momentum at d: P_{t-1}/P_{t-31}
    idx = panel2.index.get_loc(d)
    if idx < 32: continue
    p1 = panel2.iloc[idx-1]; p31 = panel2.iloc[idx-31]
    mom = {t: p1[t]/p31[t]-1 for t in assets if pd.notna(p1[t]) and pd.notna(p31[t])}
    if len(mom) < 10: continue
    top3 = sorted(mom, key=mom.get, reverse=True)[:3]
    k = mi % 3
    sub_w[k] = {t: 1/3 for t in top3}
    if any(not s for s in sub_w): continue
    total = {}
    for s in sub_w:
        for t, v in s.items(): total[t] = total.get(t, 0) + v/3
    decisions.append((d, total))
W = weights_frame(panel2, pool, decisions)
print("r861 decisions", len(W), W.index[0], W.index[-1])
bh.finish_monthly("r861", panel2, W, {"id":"r861","rule":"timing luck 30d top3 quarterly 3-offset"})

# r862 DW regional
pool3 = ["PDP","PIZ","PIE","SPY"]
panel3 = cb.load_panel(pool3, start="2005-01-01", end="2026-12-23")
me3 = panel3.resample("M").last()
dec3 = panel3.groupby(panel3.index.to_period("M")).apply(lambda x: x.index[-1])
decisions = []
for per, d in dec3.items():
    past_idx = me3.index[me3.index.to_period("M") == (per - 6)]
    cur_idx = me3.index[me3.index.to_period("M") == per]
    if len(past_idx)==0 or len(cur_idx)==0: continue
    cur = me3.loc[cur_idx[0]]; past = me3.loc[past_idx[0]]
    mom = {t: cur[t]/past[t]-1 for t in ["PDP","PIZ","PIE"] if pd.notna(cur[t]) and pd.notna(past[t])}
    if len(mom) < 3: continue
    top2 = sorted(mom, key=mom.get, reverse=True)[:2]
    decisions.append((d, {t: 0.5 for t in top2}))
W = weights_frame(panel3, pool3, decisions)
print("r862 decisions", len(W), W.index[0], W.index[-1])
bh.finish_monthly("r862", panel3, W, {"id":"r862","rule":"DW regional 6m top2"})

# r863 factor rotation 12-1
pool4 = ["SDY","VIG","SPHQ","SPLV","SPY"]
panel4 = cb.load_panel(pool4, start="2005-01-01", end="2026-12-23")
me4 = panel4.resample("M").last()
dec4 = panel4.groupby(panel4.index.to_period("M")).apply(lambda x: x.index[-1])
decisions = []
for per, d in dec4.items():
    a_idx = me4.index[me4.index.to_period("M") == (per - 1)]
    b_idx = me4.index[me4.index.to_period("M") == (per - 13)]
    if len(a_idx)==0 or len(b_idx)==0: continue
    a = me4.loc[a_idx[0]]; b = me4.loc[b_idx[0]]
    mom = {t: a[t]/b[t]-1 for t in ["SDY","VIG","SPHQ","SPLV"] if pd.notna(a[t]) and pd.notna(b[t])}
    if len(mom) < 4: continue
    top2 = sorted(mom, key=mom.get, reverse=True)[:2]
    decisions.append((d, {t: 0.5 for t in top2}))
W = weights_frame(panel4, pool4, decisions)
print("r863 decisions", len(W), W.index[0], W.index[-1])
bh.finish_monthly("r863", panel4, W, {"id":"r863","rule":"factor ETF 12-1 top2"})
