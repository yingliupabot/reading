"""Batch5 2026-12-24: r111, r347 updates + r908 FAA. PRE_REGISTER_batch5.md."""
import sys, traceback
import numpy as np, pandas as pd
from backtest_batch3 import closes, month_end_weights, run_maybe_ib, fred

def r111():
    c = closes(["SPY","EFA","TLT"])
    def score(t, i):
        return sum(c[t].iloc[i]/c[t].iloc[i-n]-1 for n in (21,63,126))
    def decide(d):
        i = c.index.get_loc(d)
        if i < 126: return None
        s = {t: score(t, i) for t in ("SPY","EFA")}
        best = max(s, key=s.get)
        return {best: 1.0} if s[best] > 0 else {"TLT": 1.0}
    w = month_end_weights(c, decide)
    run_maybe_ib("r111-accelerating-dual-momentum", w, "2018-05-02", "月频")

def r347():
    c = closes(["IWD","GLD","IEF","QQQ","SHY","SPY"])
    unrate = fred("UNRATE")
    sma200 = c.SPY.rolling(200).mean()
    def decide(d):
        avail = unrate[unrate.index <= d - pd.Timedelta(days=30)]
        if len(avail) < 13: return None
        econ_good = avail.iloc[-1] < avail.tail(12).mean()
        mkt_good = c.SPY.loc[d] > sma200.loc[d]
        fourth = "QQQ" if (econ_good or mkt_good) else "SHY"
        return {"IWD":0.25,"GLD":0.25,"IEF":0.25, fourth:0.25}
    w = month_end_weights(c, decide)
    run_maybe_ib("r347-lethargic-asset-allocation", w, "2019-12-01", "月频", cash=("SHY",))

def r908():
    tickers = ["SPY","EFA","EEM","SHY","IEF","DBC","VNQ"]
    c = closes(tickers)
    rets = np.log(c).diff()
    def decide(d):
        i = c.index.get_loc(d)
        if i < 84: return None
        mom = c.iloc[i]/c.iloc[i-84]-1
        vol = rets.iloc[i-83:i+1].std()
        corr = rets.iloc[i-83:i+1].corr()
        avg_corr = (corr.sum() - 1) / (len(tickers)-1)
        if mom.isna().any() or vol.isna().any() or avg_corr.isna().any(): return None
        score = mom.rank(ascending=False) + 0.5*vol.rank() + 0.5*avg_corr.rank()
        top = score.nsmallest(3).index
        return {t: 1/3 for t in top if mom[t] > 0}
    w = month_end_weights(c, decide)
    run_maybe_ib("r908-keller-faa-original", w, "2012-01-01", "月频", cash=("SHY",))

if __name__ == "__main__":
    for n in (sys.argv[1:] or ["r111","r347","r908"]):
        try: globals()[n]()
        except Exception:
            print(n, "FAILED"); traceback.print_exc()
