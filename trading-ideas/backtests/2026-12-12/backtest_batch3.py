"""Batch3 backtests 2026-12-12. Rules in PRE_REGISTER_batch3.md."""
import json, urllib.request
import numpy as np, pandas as pd
from common_bt import *
from backtest_batch1 import daily_eval, monthly_eval

def weights_from_pos(pos, cols):
    w = pd.DataFrame({cols[0]: pos, "CASH": 1-pos})
    return w[(w != w.shift(1)).any(axis=1)]

def cboe(name):
    path = os.path.join(WORK, f"cboe_{name}.csv")
    if not os.path.exists(path):
        url = f"https://cdn.cboe.com/api/global/us_indices/daily_prices/{name}_History.csv"
        req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0"})
        open(path,"wb").write(urllib.request.urlopen(req, timeout=60).read())
    df = pd.read_csv(path)
    df.columns = [c.strip() for c in df.columns]
    dcol = [c for c in df.columns if "DATE" in c.upper()][0]
    ccol = [c for c in df.columns if c.upper() in ("CLOSE","SKEW","VVIX","VIX9D","VIX")][-1]
    s = pd.Series(df[ccol].values, index=pd.to_datetime(df[dcol])).sort_index()
    print(name, len(s), s.index[0].date(), s.index[-1].date())
    return s

def r272():
    print("\n=== r272 Double 7s ===")
    panel = load_panel(["SPY"]); c = panel["SPY"]
    buy = (c > c.rolling(200).mean()) & (c == c.rolling(7).min())
    sell = c == c.rolling(7).max()
    pos = pd.Series(np.nan, index=c.index); pos[buy] = 1; pos[sell] = 0
    pos = pos.ffill().fillna(0).loc["2005-12-30":"2026-11-29"]
    meta = {"id":"r272-connors-double-7s-spy","in_market_frac":float(pos.mean())}
    return daily_eval(panel, weights_from_pos(pos, ["SPY"]), meta, "results_r272.json", start="2006-01-01")

def timing_spy(signal_long, start, eid, fname):
    panel = load_panel(["SPY"])
    pos = signal_long.reindex(panel.index).ffill().astype(float)
    pos = pos.loc[pd.Timestamp(start)-pd.Timedelta(days=10):"2026-11-29"].dropna()
    meta = {"id":eid,"in_market_frac":float(pos.mean()),"switches":int((pos!=pos.shift(1)).sum())}
    return daily_eval(panel, weights_from_pos(pos, ["SPY"]), meta, fname, start=start)

def r273():
    print("\n=== r273 VIX9D/VIX ===")
    v9, v = cboe("VIX9D"), cboe("VIX")
    return timing_spy((v9 < v.reindex(v9.index)).astype(float), "2011-01-10", "r273-vix9d-vix-contango-spy", "results_r273.json")

def r274():
    print("\n=== r274 SKEW<140 ===")
    s = cboe("SKEW")
    return timing_spy((s < 140).astype(float), "2006-01-03", "r274-skew140-timing-spy", "results_r274.json")

def r275():
    print("\n=== r275 KAMA ===")
    panel = load_panel(["SPY"]); c = panel["SPY"]
    er = (c - c.shift(10)).abs() / c.diff().abs().rolling(10).sum()
    sc = (er*(2/3 - 2/31) + 2/31)**2
    kama = pd.Series(np.nan, index=c.index); kama.iloc[10] = c.iloc[10]
    for i in range(11, len(c)):
        kama.iloc[i] = kama.iloc[i-1] + sc.iloc[i]*(c.iloc[i]-kama.iloc[i-1])
    pos = (c > kama).astype(float).loc["2005-12-30":"2026-11-29"]
    meta = {"id":"r275-kama-cross-spy","in_market_frac":float(pos.mean()),
            "switches":int((pos!=pos.shift(1)).sum())}
    return daily_eval(panel, weights_from_pos(pos, ["SPY"]), meta, "results_r275.json", start="2006-01-01")

def r276():
    print("\n=== r276 VVIX/VIX ===")
    vv, v = cboe("VVIX"), cboe("VIX")
    vv = vv.where(vv >= 30)
    ratio = (vv / v.reindex(vv.index)).dropna()
    return timing_spy((ratio < 6).astype(float), "2007-01-03", "r276-vvix-vix-ratio-spy", "results_r276.json")

def r277():
    print("\n=== r277 Wiki BTC ===")
    path = os.path.join(WORK, "wiki_bitcoin.json")
    if not os.path.exists(path):
        url = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
               "en.wikipedia/all-access/all-agents/Bitcoin/daily/2015070100/2026121100")
        req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0 research"})
        open(path,"wb").write(urllib.request.urlopen(req, timeout=60).read())
    items = json.load(open(path))["items"]
    views = pd.Series({pd.Timestamp(i["timestamp"][:8]): i["views"] for i in items}).sort_index()
    print("views", len(views), views.index[0].date(), views.index[-1].date())
    panel = load_panel(["SPY","BTC-USD"])
    delta = views.diff()
    pos = pd.Series(np.where(delta > 0, -1.0, 1.0), index=delta.index).dropna()
    pos = pos.reindex(panel.index).ffill().loc["2015-07-02":"2026-11-29"].dropna()
    w = pd.DataFrame({"BTC-USD": pos})
    chg = w[w["BTC-USD"] != w["BTC-USD"].shift(1)]
    meta = {"id":"r277-wiki-attention-btc-ls","flips":int(len(chg)),
            "short_frac":float((pos<0).mean())}
    return daily_eval(panel, chg, meta, "results_r277.json", has_short=True, start="2015-07-03")

def r278():
    print("\n=== r278 BTC/ETH leader ===")
    panel = load_panel(["SPY","BTC-USD","ETH-USD"])
    mom = {t: panel[t]/panel[t].shift(20)-1 for t in ("BTC-USD","ETH-USD")}
    sma = {t: panel[t].rolling(50).mean() for t in ("BTC-USD","ETH-USD")}
    rows = {}; leader = None
    for d in panel.index:
        if d < pd.Timestamp("2017-12-01") or d > pd.Timestamp("2026-11-29"): continue
        if not all(np.isfinite(mom[t].get(d, np.nan)) for t in mom): continue
        cand = max(mom, key=lambda t: mom[t][d])
        if leader is None or mom[cand][d] - mom[leader][d] > 0.02: leader = cand
        w = {leader: 1.0} if panel[leader][d] > sma[leader][d] else {"CASH": 1.0}
        rows[d] = w
    weights = pd.DataFrame(rows).T.fillna(0.0)
    chg = weights[(weights != weights.shift(1)).any(axis=1)]
    meta = {"id":"r278-btc-eth-leader-rotation","decisions":len(weights)}
    return daily_eval(panel, chg, meta, "results_r278.json", start="2017-12-02")

def r279():
    print("\n=== r279 USO/TLT long-only rescue ===")
    panel = load_panel(["SPY","TLT","USO"])
    tlt, uso = panel["TLT"], panel["USO"]
    both_below = (tlt < tlt.rolling(14).mean()) & (uso < uso.rolling(30).mean())
    both_above = (tlt > tlt.rolling(14).mean()) & (uso > uso.rolling(30).mean())
    pos = pd.Series(np.nan, index=panel.index); pos[both_below] = 1; pos[both_above] = 0
    pos = pos.ffill().loc["2006-05-31":"2026-11-29"].dropna()
    meta = {"id":"r279-uso-tlt-longonly-rescue","in_market_frac":float(pos.mean())}
    return daily_eval(panel, weights_from_pos(pos, ["TLT"]), meta, "results_r279.json", start="2006-06-01")

def r280():
    print("\n=== r280 Snapback full-notional rescue ===")
    import yfinance as yf
    raw = yf.download("SPY", start="2005-01-01", end="2026-12-12", auto_adjust=False, progress=False)
    if isinstance(raw.columns, pd.MultiIndex): raw.columns = [c[0] for c in raw.columns]
    panel = load_panel(["SPY"]); idx = panel.index; ohlc = raw.reindex(idx)
    h, l, c = ohlc["High"], ohlc["Low"], ohlc["Close"]
    tr = pd.concat([h-l, (h-c.shift(1)).abs(), (l-c.shift(1)).abs()], axis=1).max(axis=1)
    atr10 = tr.rolling(10).mean(); rng25 = (h-l).rolling(25).mean()
    ibs = (c-l)/(h-l)
    sig = (ibs < 0.2) & (c > c.rolling(200).mean()) & (c < h.rolling(10).max() - 2.5*rng25)
    w = pd.Series(0.0, index=idx); state = None; trades = 0
    for i, d in enumerate(idx):
        if state is None:
            if d >= pd.Timestamp("2005-12-01") and bool(sig.get(d, False)) and np.isfinite(atr10.get(d, np.nan)):
                state = {"entry": c[d], "stop": c[d]-2.5*atr10[d], "bars": 0, "half": False}
                trades += 1; w[d] = 1.0
        else:
            state["bars"] += 1
            if not state["half"] and c[d] >= state["entry"] + (state["entry"]-state["stop"]):
                state["half"] = True
            if (c[d] <= state["stop"]) or (c[d] > h.iloc[i-1]) or state["bars"] >= 10:
                w[d] = 0.0; state = None
            else:
                w[d] = 0.5 if state["half"] else 1.0
    pos = w.loc["2005-12-30":"2026-11-29"]
    meta = {"id":"r280-snapback-fullnotional-rescue","trades":trades}
    return daily_eval(panel, weights_from_pos(pos, ["SPY"]), meta, "results_r280.json", start="2006-01-01")

def aqr_series(fname, sheet_candidates):
    path = os.path.join(WORK, fname)
    if not os.path.exists(path):
        url = "https://www.aqr.com/-/media/AQR/Documents/Insights/Data-Sets/" + fname
        req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0"})
        open(path,"wb").write(urllib.request.urlopen(req, timeout=120).read())
    xl = pd.ExcelFile(path)
    print(fname, xl.sheet_names)
    for sh in xl.sheet_names:
        if any(k.lower() in sh.lower() for k in sheet_candidates):
            df = pd.read_excel(path, sheet_name=sh, header=None)
            print(" sheet", sh, df.shape); print(df.head(12).to_string())
            return df
    return None

def parse_aqr(df, colname):
    # find header row containing DATE and colname
    for i in range(min(30, len(df))):
        row = [str(x).strip() for x in df.iloc[i]]
        if any("DATE" == x.upper() for x in row) and any(colname.upper() == x.upper() for x in row):
            di = [x.upper() for x in row].index("DATE")
            ci = [x.upper() for x in row].index(colname.upper())
            sub = df.iloc[i+1:, [di, ci]].copy()
            sub.columns = ["date","val"]
            sub["date"] = pd.to_datetime(sub["date"], errors="coerce")
            sub = sub.dropna()
            s = pd.Series(pd.to_numeric(sub["val"], errors="coerce").values,
                          index=sub["date"].dt.to_period("M")).dropna()
            return s
    raise RuntimeError(f"col {colname} not found")

def aqr_eval(s, eid, num):
    panel = load_panel(["SPY"])
    spy = to_monthly(panel["SPY"].pct_change())
    s = s.loc["2006-01":"2026-10"]
    spy = spy.reindex(s.index)
    assert spy.notna().all() and len(s) >= 180, (eid, len(s))
    bear = bear_mask_monthly(panel["SPY"], [p.end_time for p in s.index])
    outs = {b: s - b - 0.005/12 for b in (0.0010, 0.0020, 0.0040)}
    out = run_gate(outs[0.0010], spy, freq="M", self_financing=True, turnover_per_year=24.0,
                   strat_by_cost={10: outs[0.0020], 20: outs[0.0040]}, has_short=True, bear=bear)
    meta = {"id":eid,"n_months":len(s),"trades_legs":2*len(s),
            "first":str(s.index[0]),"last":str(s.index[-1])}
    summarize(out); print(meta)
    write_results(f"results_r{num}.json", out, meta)
    return out

def r281_283():
    df = aqr_series("Quality-Minus-Junk-Factors-Monthly.xlsx", ["QMJ Factors"])
    for col, eid, num in [("USA","r281-aqr-qmj-us",281), ("Global","r282-aqr-qmj-global",282)]:
        try:
            s = parse_aqr(df, col); print(eid, len(s), s.index[0], s.index[-1]); aqr_eval(s, eid, num)
        except Exception as e: print(eid, "ERR", repr(e))
    df2 = aqr_series("HML-Devil-Factors-Monthly.xlsx", ["HML Devil"])
    for col in ["USA","US","United States"]:
        try:
            s = parse_aqr(df2, col); print("r283", col, len(s), s.index[0], s.index[-1])
            aqr_eval(s, "r283-aqr-hml-devil-us", 283); break
        except Exception as e: print("r283", col, "ERR", repr(e))

if __name__ == "__main__":
    import sys
    fns = {"r272":r272,"r273":r273,"r274":r274,"r275":r275,"r276":r276,"r277":r277,
           "r278":r278,"r279":r279,"r280":r280,"aqr":r281_283}
    for k in (sys.argv[1:] or list(fns)): fns[k]()
