"""Batch3 2026-12-26: quarterly losers, IBS<0.80 core, pre-FOMC overlay."""
import numpy as np, pandas as pd
import judge_bt, yahoo_fetch

# 1 quarterly losers
pool = "EWW EWL EWG EWS EWA EWU MCHI EWY EWT EWJ EWC EWP INDA EWZ ARGT".split()
c = pd.DataFrame({t: yahoo_fetch.fetch(t)["Close"] for t in pool})
qret = c.resample("Q").last().pct_change()
rows = {}
for qend, r in qret.iterrows():
    if qend < pd.Timestamp("2013-01-01") or r.isna().any(): continue
    # decision date = last trading day <= quarter end
    d = c.index[c.index <= qend][-1]
    losers = r.nsmallest(5).index
    rows[d] = {t: 0.2 if t in losers else 0.0 for t in pool}
w = pd.DataFrame(rows).T.fillna(0.0)
print("quarterly decisions", len(w))
judge_bt.run("mdpi-quarterly-losers-country", w, "2026-12-04", frequency="季频",
             window_start="2013-01-01")

# 2 IBS<0.80 core
pool2 = "QQQ IWM EWJ EWH FXI EWU EWG EWQ EWP EWA EPI EWD EWS EWI EWY".split()
cols = {}
for t in pool2:
    df = yahoo_fetch.fetch(t)
    df = df[(df.index >= "2010-06-01") & (df.index < "2026-12-26")]
    ibs = (df.Close - df.Low) / (df.High - df.Low)
    cols[t] = (ibs < 0.80).astype(float) / len(pool2)
w2 = pd.DataFrame(cols).fillna(0.0)
w2 = w2[w2.index >= "2011-01-01"]
print("ibs core avg exposure", float(w2.sum(axis=1).mean()))
try:
    judge_bt.run("quantpedia-ibs80-core", w2, "2026-12-21", frequency="日频",
                 window_start="2011-01-01")
except ValueError as e:
    print("short-line cost required:", e)
    import gate
    costs = []
    for t in pool2:
        med = float(yahoo_fetch.fetch(t)["Close"].median())
        costs.append(round(gate.ib_cost_bps(med, judge_bt.SPREADS.get(t, 20.0)), 3))
    print("ib costs", costs)
    judge_bt.run("quantpedia-ibs80-core", w2, "2026-12-21", frequency="日频",
                 window_start="2011-01-01", cost_override=costs)

# 3 pre-FOMC overlay: SPY 1.0 always, +IVV 1.0 set day before statement
fomc = pd.read_csv("../2026-12-15-daily-digging/_work/fomc_dates.csv", parse_dates=["date"])["date"]
fomc = [d for i, d in enumerate(fomc) if i == len(fomc) - 1 or (fomc[i + 1] - d).days > 3]
print("fomc statement days", len(fomc), fomc[0].date(), fomc[-1].date())
spy = yahoo_fetch.fetch("SPY")["Close"]
idx = spy.index[(spy.index >= "2006-01-01") & (spy.index < "2026-12-26")]
ivv_w = pd.Series(0.0, index=idx)
for d in fomc:
    prior = idx[idx < d]
    if len(prior): ivv_w[prior[-1]] = 1.0
w3 = pd.DataFrame({"SPY": 1.0, "IVV": ivv_w}, index=idx)
judge_bt.run("openfamilyoffice-prefomc-overlay", w3, "2026-12-10", frequency="日频")
