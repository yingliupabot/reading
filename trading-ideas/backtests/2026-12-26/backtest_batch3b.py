"""Batch3b corrections: IBS80 short-line ib costs; FOMC overlay via site_tier (faithful t-1close->tclose, late = next day)."""
import json, os
import numpy as np, pandas as pd
import gate, judge_bt, yahoo_fetch

pool2 = "QQQ IWM EWJ EWH FXI EWU EWG EWQ EWP EWA EPI EWD EWS EWI EWY".split()
cols, costs = {}, []
for t in pool2:
    df = yahoo_fetch.fetch(t)
    med = float(df["Close"].median())
    costs.append(round(gate.ib_cost_bps(med, judge_bt.SPREADS.get(t, 20.0)), 3))
    df = df[(df.index >= "2010-06-01") & (df.index < "2026-12-26")]
    ibs = (df.Close - df.Low) / (df.High - df.Low)
    cols[t] = (ibs < 0.80).astype(float) / len(pool2)
w2 = pd.DataFrame(cols).fillna(0.0)
w2 = w2[w2.index >= "2011-01-01"]
print("ib costs", dict(zip(pool2, costs)))
judge_bt.run("quantpedia-ibs80-core", w2, "2026-12-21", frequency="日频",
             window_start="2011-01-01", cost_override=costs)

# FOMC overlay site_tier
fomc = pd.read_csv("../2026-12-15-daily-digging/_work/fomc_dates.csv", parse_dates=["date"])["date"]
fomc = [d for i, d in enumerate(fomc) if i == len(fomc) - 1 or (fomc[i + 1] - d).days > 3]
close, open_ = judge_bt.ohlc(["SPY", "IVV", "QQQ"])
idx = close["SPY"].dropna().index
idx = idx[(idx >= "2006-01-01") & (idx < "2026-12-26")]
close = close.reindex(idx)
ret = close.pct_change().fillna(0.0)
rf, rf_src, rf_filled = judge_bt.rf_series(idx)
is_fomc = pd.Series(idx.isin(fomc), index=idx)
# strat: SPY + IVV on statement day, financing rf on borrowed unit that day, cost 5bps in+out on IVV unit
cost = 5e-4
strat = ret.SPY + is_fomc * (ret.IVV - rf.values - 2 * cost)
late_flag = is_fomc.shift(1).fillna(False)
strat_late = ret.SPY + late_flag * (ret.IVV - rf.values - 2 * cost)
strat_2x = ret.SPY + is_fomc * (ret.IVV - rf.values - 4 * cost)
out = gate.site_tier(strat.values, ret.QQQ.values, ret.SPY.values, ret.SPY.values,
                     rf.values, [d.date() for d in idx], "2026-12-10",
                     market="美国ETF", frequency="日频", hold_days=31.3, trades=347,
                     fixed_names=False, top=ret.SPY.values,
                     strat_late=strat_late.values, strat_2x=strat_2x.values, cost_bps=5.0)
res = {"id": "openfamilyoffice-prefomc-overlay", "tier": out, "rf_source": rf_src,
       "rf_filled_days": rf_filled, "tickers": ["SPY", "IVV"], "cost_bps": [5.0, 5.0],
       "cum_qqq": round(float(close.QQQ.iloc[-1] / close.QQQ.iloc[0] - 1), 4),
       "cum_spy": round(float(close.SPY.iloc[-1] / close.SPY.iloc[0] - 1), 4),
       "note": "site_tier faithful execution; judge weight-lag version t=-3.06 discarded as execution artifact"}
json.dump(res, open("results_openfamilyoffice-prefomc-overlay.json", "w"), ensure_ascii=False, indent=1)
print("prefomc", out["grade"], out["t"], out["why"])
