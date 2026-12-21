"""Batch4 r779-r788. See PRE_REGISTER_batch4.md."""
import numpy as np, pandas as pd
import common_bt as cb
from backtest_batch1 import finish, panel, ohlc, SPY, spy_d
from backtest_batch3 import dip_strategy, wilder_rsi

def hedge_monthly(rid, long_t, short_t, start, note):
    p = panel([long_t, short_t, "SPY"], start="2005-01-01")
    me = p.resample("M").last()
    rets = me.pct_change().loc[start:"2026-11-30"].dropna(subset=[long_t, short_t])
    print(rid, "months", len(rets), rets.index[0].date(), rets.index[-1].date())
    dw = 2.0  # both legs rebalanced monthly approx turnover 2*drift; use fixed 0.2 avg? compute drift below
    # drift turnover: weights drift from 1/-1 by relative returns
    turn = []
    for i in range(len(rets)):
        rl, rs = rets[long_t].iloc[i], rets[short_t].iloc[i]
        # end weights before rebalance (NAV approx 1+rl-rs)
        nav = 1 + rl - rs
        wl, ws = (1+rl)/nav, -1*(1+rs)/nav
        turn.append(abs(wl-1) + abs(ws+1))
    dw_s = pd.Series(turn, index=rets.index)
    strat = {}
    for b in (5, 10, 20):
        s = rets[long_t] - rets[short_t] - 0.005/12 - dw_s*b/10000
        strat[b] = s
    meta = {"id": rid, "freq": "M", "months": int(len(rets)), "note": note}
    return finish(rid.split("-")[0], strat, spy_d, "M", meta, int(len(rets)*2),
                  float(dw_s.sum()), len(rets)/12, bear_close=SPY, has_short=True)

def r779(): return hedge_monthly("r779-sphq-spy-hedge", "SPHQ", "SPY", "2006-12-01",
                                 "S&P500 Quality long / SPY short monthly; index changed 2016-03")
def r780(): return hedge_monthly("r780-rwl-spy-hedge", "RWL", "SPY", "2008-03-01",
                                 "Revenue-weighted long / SPY short monthly")
def r781(): return hedge_monthly("r781-rpg-rpv-pure-style", "RPG", "RPV", "2006-04-01",
                                 "Pure Growth long / Pure Value short monthly")
def r782(): return hedge_monthly("r782-usmv-spy-hedge", "USMV", "SPY", "2011-11-01",
                                 "MSCI MinVol long / SPY short monthly")
def r783(): return hedge_monthly("r783-sdiv-spy-hedge", "SDIV", "SPY", "2011-07-01",
                                 "Global SuperDividend long / SPY short monthly")
def r784(): return hedge_monthly("r784-cn-dividend-510880-510300-hedge", "510880.SS", "510300.SS",
                                 "2012-06-01", "SSE dividend ETF long / CSI300 ETF short monthly, CNY")

def r785():
    s = ohlc("AAPL", start="2005-01-01")
    hh = s["High"].rolling(2).max(); ll = s["Low"].rolling(2).min()
    wr = -100*(hh - s["Close"])/(hh-ll).replace(0, np.nan)
    entry = wr < -90
    exit_ = (s["Close"] > s["High"].shift(1)) | (wr > -30)
    return dip_strategy("r785", "AAPL", entry.fillna(False), exit_.fillna(False),
                        {"id": "r785-aapl-williams-r2-dip", "freq": "D",
                         "note": "%R2<-90 buy, close>yday high or %R2>-30 sell; single-stock selection flaw"})

def r786():
    s = ohlc("SPY", start="2005-01-01")
    c = s["Close"]
    rsi2 = wilder_rsi(c, 2); rsi5 = wilder_rsi(c, 5)
    sma200 = c.rolling(200).mean(); sma5 = c.rolling(5).mean()
    ibs = (c - s["Low"])/(s["High"]-s["Low"]).replace(0, np.nan)
    states = []
    # rule1
    def state_machine(entry, exit_):
        pos = pd.Series(0.0, index=c.index); st = 0
        for i in range(len(c)):
            if st == 0 and entry.iloc[i]: st = 1
            elif st == 1 and exit_.iloc[i]: st = 0
            pos.iloc[i] = st
        return pos
    states.append(state_machine(((rsi2 < 10) & (c > sma200)).fillna(False),
                                (c > sma5).fillna(False)))
    states.append(state_machine((ibs < 0.2).fillna(False), (ibs > 0.8).fillna(False)))
    down3 = (c.diff() < 0) & (c.diff().shift(1) < 0) & (c.diff().shift(2) < 0)
    states.append(state_machine(((rsi5 < 30) & down3 & (rsi5.shift(3) < 60) & (c > sma200)).fillna(False),
                                (rsi5 > 50).fillna(False)))
    # rule4 turnaround tuesday: Monday close < Friday close -> hold Tuesday
    dow = c.index.dayofweek
    mon_down = pd.Series(False, index=c.index)
    for i in range(1, len(c)):
        if dow[i] == 0 and c.iloc[i] < c.iloc[i-1]:  # Monday vs prior trading day (Friday)
            mon_down.iloc[i] = True
    tue = pd.Series(dow == 1, index=c.index)
    # state: enter Monday close, exit Tuesday close
    states.append(state_machine(mon_down, tue))
    union = pd.concat(states, axis=1).max(axis=1)
    held = union.shift(1)
    df = pd.DataFrame({"c": c, "held": held}).loc["2006-01-01":].dropna()
    ret = df["c"].pct_change(); h = df["held"]
    rf = cb.rf_series(df.index); dw = h.diff().abs().fillna(0)
    strat = {b: (h*ret + (1-h)*rf - dw*b/10000).dropna() for b in (5,10,20)}
    meta = {"id": "r786-empiricalab-four-dip-union", "freq": "D",
            "trades": int((dw>0).sum()//2), "note": "4 dip rules union, in-market %.3f" % h.mean()}
    return finish("r786", strat, spy_d, "D", meta, int((dw>0).sum()),
                  float(dw.sum()), len(strat[5])/252, bear_close=SPY)

def r787():
    s = ohlc("SPY", start="2005-01-01")
    ma = s["Close"].rolling(20).mean(); sd = s["Close"].rolling(20).std()
    entry = s["Close"] < ma - 2*sd
    exit_ = s["Close"] > ma
    return dip_strategy("r787", "SPY", entry.fillna(False), exit_.fillna(False),
                        {"id": "r787-spy-bollinger-dip", "freq": "D",
                         "note": "close<BB20-2sd buy, close>MA20 sell"})

def r788():
    p = panel(["SPY", "BIL"], start="2005-01-01").dropna()
    c = p["SPY"]; sma = c.rolling(200).mean()
    above = (c > sma); below = (c < sma)
    run_above = above.groupby((~above).cumsum()).cumsum()
    run_below = below.groupby((~below).cumsum()).cumsum()
    w_spy = pd.Series(np.nan, index=c.index)
    w_spy[run_above >= 5] = 1.0
    w_spy[run_below >= 5] = 0.5
    slope_down = sma < sma.shift(5)
    w_spy[slope_down & below] = 0.0
    extreme = c < sma*0.8
    w_spy[extreme] = 0.5
    w_spy = w_spy.ffill().fillna(1.0)
    w = pd.DataFrame({"SPY": w_spy, "BIL": 1-w_spy})
    dec = {d: w.loc[d] for d in w.index if d >= pd.Timestamp("2005-12-01")}
    from backtest_batch1 import simulate
    strat, to, legs = simulate(p, dec)
    strat = {b: s[s.index >= "2006-01-01"] for b, s in strat.items()}
    switches = int((w_spy.diff().abs() > 0).sum())
    print("r788 switches", switches, "legs", legs)
    meta = {"id": "r788-pacer-trendpilot-3state", "freq": "D", "switches": switches,
            "note": "5d confirm 3-state + slope + extreme trigger, BIL cash leg"}
    return finish("r788", strat, spy_d, "D", meta, legs, to,
                  len(strat[5])/252, bear_close=SPY)

if __name__ == "__main__":
    import sys
    for name in (sys.argv[1:] or ["r779","r780","r781","r782","r783","r784","r785","r786","r787","r788"]):
        globals()[name]()
