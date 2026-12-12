"""Batch1 backtests 2026-12-12: r214, r213, r235, r236, r237, r238.
Rules frozen in PRE_REGISTER_batch1.md. Gate v2026-12-09 via common_bt."""
import itertools, json
import numpy as np, pandas as pd
from common_bt import *

VENV_NOTE = "yahoo adj close 2026-12-12"

def monthly_eval(panel, weights, meta, name):
    spy_d = panel["SPY"].pct_change()
    outs = {}
    for bps in (5, 10, 20):
        sd, turn, legs = strat_daily(panel, weights, cost_bps=bps)
        sd = sd.loc[:"2026-11-30"]
        sm = to_monthly(sd); spm = to_monthly(spy_d.loc[sd.index])
        common = sm.index.intersection(spm.index)
        outs[bps] = (sm.loc[common], spm.loc[common], turn, legs)
    sm, spm, turn, legs = outs[5]
    yrs = len(sm) / 12
    bear = bear_mask_monthly(panel["SPY"], [p.end_time for p in sm.index])
    out = run_gate(sm, spm, freq="M", turnover_per_year=turn / yrs,
                   strat_by_cost={b: outs[b][0] for b in (10, 20)}, bear=bear)
    meta.update({"trades_legs": legs, "turnover_total_oneway": turn,
                 "turnover_per_year": turn / yrs, "n_months": len(sm)})
    summarize(out); print(meta)
    write_results(name, out, meta)
    return out, meta

def daily_eval(panel, weights, meta, name, has_short=False, start=None, end="2026-11-30"):
    spy_d = panel["SPY"].pct_change()
    outs = {}
    for bps in (5, 10, 20):
        sd, turn, legs = strat_daily(panel, weights, cost_bps=bps)
        sd = sd.loc[:end]
        if start: sd = sd.loc[start:]
        outs[bps] = (sd, turn, legs)
    sd, turn, legs = outs[5]
    spy = spy_d.loc[sd.index].fillna(0)
    yrs = len(sd) / 252
    bear = bear_mask_daily(panel["SPY"], sd.index)
    out = run_gate(sd, spy, freq="D", turnover_per_year=turn / yrs,
                   strat_by_cost={b: outs[b][0] for b in (10, 20)},
                   has_short=has_short, bear=bear)
    meta.update({"trades_legs": legs, "turnover_total_oneway": turn,
                 "turnover_per_year": turn / yrs, "n_days": len(sd)})
    summarize(out); print(meta)
    write_results(name, out, meta)
    return out, meta

# ---------- r214 HAA-Gated Triplet ----------
def r214():
    print("\n=== r214 HAA-Gated Triplet ===")
    pool = ["SPY","QQQ","IWM","VNQ","IEF","TLT","EFA","EEM","DBC","GLD"]
    panel = load_panel(pool + ["TIP","BIL"])
    me = panel.resample("ME").last()
    def score(t, m, ns):
        return float(np.mean([me[t].loc[m]/me[t].shift(n).loc[m]-1 for n in ns]))
    dret = panel.pct_change()
    rows = {}
    decisions = [m for m in me.index if pd.Timestamp("2008-05-31") <= m <= pd.Timestamp("2026-10-31")]
    canary_off = 0
    for m in decisions:
        tip_s = sum(me["TIP"].loc[m]/me["TIP"].shift(n).loc[m]-1 for n in (1,3,6,12))
        if tip_s <= 0:
            canary_off += 1
            def_s = {t: sum(me[t].loc[m]/me[t].shift(n).loc[m]-1 for n in (1,3,6,12)) for t in ("IEF","BIL")}
            w = {max(def_s, key=def_s.get): 1.0}
        else:
            bil_s = score("BIL", m, (3,6,12))
            ranked = sorted(pool, key=lambda t: score(t, m, (3,6,12)), reverse=True)
            qual = [t for t in ranked if score(t, m, (3,6,12)) > bil_s][:5]
            if len(qual) >= 3:
                end_i = panel.index.searchsorted(m, side="right") - 1
                window = panel.index[max(0, end_i-251):end_i+1]
                best, bc = None, 1e9
                for combo in itertools.combinations(qual, 3):
                    cm = dret[list(combo)].loc[window].corr().values
                    avg = (cm.sum()-3)/6
                    if avg < bc: bc, best = avg, combo
                w = {t: 1/3 for t in best}
            elif qual:
                w = {t: 1/3 for t in qual}; w["BIL"] = 1 - len(qual)/3
            else:
                w = {"BIL": 1.0}
        rows[m] = w
    weights = pd.DataFrame(rows).T.fillna(0.0)
    meta = {"id":"r214-haa-gated-triplet","decisions":len(decisions),"canary_off_months":canary_off}
    return monthly_eval(panel, weights, meta, "results_r214.json")

# ---------- r213 QS calendar ----------
def r213():
    print("\n=== r213 QS calendar rotation ===")
    panel = load_panel(["SPY","TLT","GLD"])
    hold = {1:"GLD",2:"GLD",3:"GLD",4:"SPY",5:"TLT",6:"TLT",7:"TLT",8:"TLT",9:"TLT",10:"SPY",11:"SPY",12:"SPY"}
    # decision at each month-end: hold next month's asset
    me_idx = panel.resample("ME").last().index
    rows = {}
    for m in me_idx:
        nxt = m + pd.offsets.MonthBegin(1)
        if pd.Timestamp("2005-12-31") <= m <= pd.Timestamp("2026-10-31"):
            rows[m] = {hold[nxt.month]: 1.0}
    weights = pd.DataFrame(rows).T.fillna(0.0)
    meta = {"id":"r213-qs-calendar-rotation","switches_per_year":4}
    return daily_eval(panel, weights, meta, "results_r213.json", start="2006-01-01")

# ---------- r235 USO/TLT ----------
def r235():
    print("\n=== r235 USO position timing TLT ===")
    panel = load_panel(["SPY","TLT","USO"])
    tlt, uso = panel["TLT"], panel["USO"]
    both_below = (tlt < tlt.rolling(14).mean()) & (uso < uso.rolling(30).mean())
    both_above = (tlt > tlt.rolling(14).mean()) & (uso > uso.rolling(30).mean())
    pos = pd.Series(np.nan, index=panel.index)
    pos[both_below] = 1.0; pos[both_above] = -1.0
    pos = pos.ffill()
    w = pd.DataFrame({"TLT": pos}).loc["2006-05-31":"2026-11-29"].dropna()
    # only decision rows where position changes (plus first)
    chg = w[w["TLT"] != w["TLT"].shift(1)]
    meta = {"id":"r235-uso-tlt-position-timing","flips":int(len(chg)),
            "long_frac":float((pos.loc[w.index]>0).mean())}
    return daily_eval(panel, chg, meta, "results_r235.json", has_short=True, start="2006-06-01")

# ---------- r236 MSFT dip ----------
def r236():
    print("\n=== r236 MSFT dip buy ===")
    import yfinance as yf
    raw = yf.download("MSFT", start="2005-01-01", end="2026-12-12", auto_adjust=False, progress=False)
    if isinstance(raw.columns, pd.MultiIndex): raw.columns = [c[0] for c in raw.columns]
    panel = load_panel(["SPY","MSFT"])
    idx = panel.index
    ohlc = raw.reindex(idx)
    h, l, c = ohlc["High"], ohlc["Low"], ohlc["Close"]
    tr = pd.concat([h-l, (h-c.shift(1)).abs(), (l-c.shift(1)).abs()], axis=1).max(axis=1)
    atr = tr.rolling(25).mean()
    ibs = (c-l)/(h-l)
    buy_sig = (c < h.rolling(10).max() - atr) & (ibs < 0.3)
    sell_sig = c > h.shift(1)
    pos = pd.Series(0.0, index=idx); state = 0; trades = 0
    for d in idx:
        if state == 0 and bool(buy_sig.get(d, False)):
            state = 1; trades += 1
        elif state == 1 and bool(sell_sig.get(d, False)):
            state = 0
        pos[d] = state
    # decision at close d -> held from d+1 via strat_daily; author buys at close d.
    # Shift decision back one day so exposure starts day after signal close is
    # conservative; instead set weight row at d-1? No: keep disclosed t+1.
    w = pd.DataFrame({"MSFT": pos, "CASH": 1-pos}).loc["2005-12-30":"2026-11-29"]
    chg = w[(w != w.shift(1)).any(axis=1)]
    meta = {"id":"r236-msft-dip-buy-ibs-atr","round_trips":trades,
            "in_market_frac":float(pos.loc["2006-01-01":"2026-11-30"].mean())}
    return daily_eval(panel, chg, meta, "results_r236.json", start="2006-01-01")

# ---------- r237 tech top2 ----------
def r237():
    print("\n=== r237 tech top2 weekly ===")
    pool = ["META","AMZN","GOOGL","TSLA","NVDA","MU"]
    panel = load_panel(["SPY"] + pool)
    mom = panel[pool] / panel[pool].shift(126) - 1
    sma200 = panel[pool].rolling(200).mean()
    fridays = [d for d in panel.index if d.weekday() == 4 and
               pd.Timestamp("2015-12-25") <= d <= pd.Timestamp("2026-11-27")]
    rows = {}
    for d in fridays:
        elig = [t for t in pool if panel[t].loc[d] > sma200[t].loc[d] and np.isfinite(mom[t].loc[d])]
        ranked = sorted(elig, key=lambda t: mom[t].loc[d], reverse=True)[:2]
        w = {t: 0.5 for t in ranked}
        if len(ranked) < 2: w["CASH"] = 1 - 0.5*len(ranked)
        rows[d] = w
    weights = pd.DataFrame(rows).T.fillna(0.0)
    meta = {"id":"r237-tech-top2-weekly-momentum","fridays":len(fridays)}
    return daily_eval(panel, weights, meta, "results_r237.json", start="2016-01-01")

# ---------- r238 snapback ----------
def r238():
    print("\n=== r238 snapback grade-A IBS SPY ===")
    import yfinance as yf
    raw = yf.download("SPY", start="2005-01-01", end="2026-12-12", auto_adjust=False, progress=False)
    if isinstance(raw.columns, pd.MultiIndex): raw.columns = [c[0] for c in raw.columns]
    panel = load_panel(["SPY"])
    idx = panel.index; ohlc = raw.reindex(idx)
    h, l, c = ohlc["High"], ohlc["Low"], ohlc["Close"]
    tr = pd.concat([h-l, (h-c.shift(1)).abs(), (l-c.shift(1)).abs()], axis=1).max(axis=1)
    atr10 = tr.rolling(10).mean(); rng25 = (h-l).rolling(25).mean()
    ibs = (c-l)/(h-l)
    sig = (ibs < 0.2) & (c > c.rolling(200).mean()) & (c < h.rolling(10).max() - 2.5*rng25)
    # simulate positions: weight decided at close, applied next day
    w = pd.Series(0.0, index=idx)
    state = None; trades = 0
    dates = list(idx)
    for i, d in enumerate(dates):
        if state is None:
            if d >= pd.Timestamp("2005-12-01") and bool(sig.get(d, False)) and np.isfinite(atr10.get(d, np.nan)):
                entry_ref = c[d]; stop = entry_ref - 2.5*atr10[d]
                notional = 0.01 / (2.5*atr10[d]/entry_ref)
                state = {"entry": entry_ref, "stop": stop, "notional": min(notional, 1.0),
                         "bars": 0, "half": False}
                trades += 1
                w[d] = state["notional"]
        else:
            state["bars"] += 1
            r_unit = state["entry"] - state["stop"]
            exit_all = (c[d] <= state["stop"]) or (c[d] > h.iloc[i-1]) or state["bars"] >= 10
            if not state["half"] and c[d] >= state["entry"] + r_unit:
                state["half"] = True
            if exit_all:
                w[d] = 0.0; state = None
            else:
                w[d] = state["notional"] * (0.5 if state["half"] else 1.0)
    wf = pd.DataFrame({"SPY": w, "CASH": 1-w}).loc["2005-12-30":"2026-11-29"]
    chg = wf[(wf != wf.shift(1)).any(axis=1)]
    meta = {"id":"r238-snapback-gradea-ibs-spy","trades":trades}
    return daily_eval(panel, chg, meta, "results_r238.json", start="2006-01-01")

if __name__ == "__main__":
    import sys
    fns = {"r214":r214,"r213":r213,"r235":r235,"r236":r236,"r237":r237,"r238":r238}
    for k in (sys.argv[1:] or list(fns)): fns[k]()
