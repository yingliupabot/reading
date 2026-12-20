"""Batch1 2026-12-20: r696-r700 QS/Empirica SPY daily dip rules. See PRE_REGISTER_batch1.md"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import common_bt as cb

def load_spy_ohlc():
    import yahoo_fetch
    df = yahoo_fetch.fetch("SPY")[["Open","High","Low","Close"]]
    print("SPY OHLC", df.shape, df.index[0].date(), df.index[-1].date())
    return df.dropna()

def rsi(close, n):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    return 100 - 100/(1 + up/dn.replace(0, np.nan))

def signals(df):
    o,h,l,c = df["Open"],df["High"],df["Low"],df["Close"]
    ibs = (c-l)/(h-l)
    demax = (h-h.shift(1)).clip(lower=0); demin = (l.shift(1)-l).clip(lower=0)
    demarker = 100*demax.rolling(5).mean()/(demax.rolling(5).mean()+demin.rolling(5).mean())
    sig = {}
    sig["demarker"] = demarker < 10
    sig["breakout_ibs"] = (h > h.shift(1).rolling(10).max()) & (ibs < 0.15)
    down = c < c.shift(1)
    sig["monday"] = pd.Series(df.index.dayofweek==0, index=df.index) & down & down.shift(1).fillna(False)
    rng25 = (h-l).rolling(25).mean()
    sig["snap"] = (c < h.rolling(10).max() - rng25) & (ibs < 0.3)
    sig["fivedaylow"] = (c < l.shift(1).rolling(5).min()) & (ibs < 0.25)
    exit_ = c > h.shift(1)
    return sig, exit_, ibs

def position(entry, exit_):
    pos = np.zeros(len(entry)); held = False
    e, x = entry.fillna(False).values, exit_.fillna(False).values
    for i in range(len(entry)):
        if held and x[i]: held = False
        elif not held and e[i]: held = True
        pos[i] = 1.0 if held else 0.0
    return pd.Series(pos, index=entry.index)

def empirica(df, ibs):
    c = df["Close"]; r2, r5 = rsi(c,2), rsi(c,5)
    sma200, sma5 = c.rolling(200).mean(), c.rolling(5).mean()
    down = c < c.shift(1)
    states = []
    states.append(position((r2<10)&(c>sma200), c>sma5))
    states.append(position(ibs<0.2, ibs>0.8))
    e3 = (r5<30)&down&down.shift(1).fillna(False)&down.shift(2).fillna(False)&(r5.shift(3)<60)&(c>sma200)
    states.append(position(e3, r5>50))
    mon = pd.Series(df.index.dayofweek==0, index=df.index)
    tue = pd.Series(df.index.dayofweek==1, index=df.index)
    p4 = np.zeros(len(df)); held=False
    for i in range(len(df)):
        if tue.values[i] and held: held=False
        elif mon.values[i] and i>=1 and c.values[i] < c.values[i-1]: held=True
        p4[i] = 1.0 if held else 0.0
    states.append(pd.Series(p4, index=df.index))
    return pd.concat(states, axis=1).max(axis=1)

def run(rid, pos, df):
    panel = pd.DataFrame({"SPY": df["Close"]})
    w = pd.DataFrame({"SPY": pos, "CASH": 1-pos}, index=df.index)
    w = w[w.index >= "2005-12-30"]
    spy_d = panel["SPY"].pct_change()
    outs = {}
    for bps in (5,10,20):
        s, turnover, legs = cb.strat_daily(panel, w, cost_bps=bps)
        s = s[s.index >= "2006-01-01"]
        outs[bps] = (s, turnover, legs)
    s, turnover, legs = outs[5]
    spy = spy_d.reindex(s.index)
    yrs = len(s)/252
    by_cost = {str(b): outs[b][0] for b in (10,20)}
    out = cb.run_gate(s, spy, freq="D", self_financing=False,
                      turnover_per_year=turnover/yrs, cost_bps=5,
                      strat_by_cost=by_cost, has_short=False,
                      bear=cb.bear_mask_daily(df["Close"], s.index))
    out = cb.add_bear(out, s, spy, cb.bear_mask_daily(df["Close"], s.index))
    out["cash_convention"] = "CASH=max(0,1-long_weight), RF on idle cash; long-only"
    out["legs"] = legs; out["in_market_frac"] = float(pos[pos.index>="2006-01-01"].mean())
    print(f"\n== {rid} legs={legs} in_market={out['in_market_frac']:.2f}")
    cb.summarize(out)
    cb.write_results(f"results_{rid}.json", out, {"id": rid, "legs": legs})
    return out

if __name__ == "__main__":
    df = load_spy_ohlc()
    sig, exit_, ibs = signals(df)
    run("r696", position(sig["demarker"], exit_), df)
    run("r697", position(sig["breakout_ibs"], exit_), df)
    run("r698", position(sig["monday"], exit_), df)
    union = sig["snap"]|sig["monday"]|sig["fivedaylow"]|sig["demarker"]|sig["breakout_ibs"]
    run("r699", position(union, exit_), df)
    run("r700", empirica(df, ibs), df)
