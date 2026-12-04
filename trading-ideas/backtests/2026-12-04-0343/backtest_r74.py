"""r74 Crypto Fear & Greed timing: F&G<50 hold BTC, >=50 cash, 1-day lag. See PRE_REGISTER_r67.md."""
import pandas as pd, numpy as np, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

BASE = os.path.dirname(os.path.abspath(__file__))
COST = 0.0005
PROBES = os.path.join(BASE, "..", "..", "probes")

fng = json.load(open(os.path.join(PROBES, "fng.json")))
# fng.json is {"data":[{timestamp, value, value_classification}, ...]} or a list
items = fng["data"] if isinstance(fng, dict) else fng
fg = pd.Series({pd.Timestamp(int(it["timestamp"]), unit="s"): int(it["value"]) for it in items})
fg.index = pd.to_datetime(fg.index).tz_localize(None)
fg = fg.sort_index()
print(f"F&G: {len(fg)} rows first={fg.index[0].date()} val={fg.iloc[0]} last={fg.index[-1].date()} val={fg.iloc[-1]}")

btc = pd.read_csv(os.path.join(BASE, "BTC_daily.csv"), index_col=0, parse_dates=True)["Adj Close"]
btc_r = btc.pct_change().dropna()
# align: F&G value dated D known at D 00:00 UTC; position for day D+1 uses value D
common = btc_r.index.intersection(fg.index)
fg_a, btc_a = fg.loc[common], btc_r.loc[common]
print(f"common days: {len(common)} first={common[0].date()} last={common[-1].date()}")

def run(threshold):
    pos = (fg_a < threshold).astype(float)  # 1 = hold BTC, 0 = cash
    pos_exec = pos.shift(1)  # execute next day close
    strat = pos_exec * btc_a
    strat = strat.dropna()
    switches = int((pos_exec.diff().abs() > 0).sum())
    cost_days = pos_exec.diff().abs() > 0
    strat = strat.copy()
    strat[cost_days] -= COST
    round_trips = (switches + 1) // 2
    return strat, switches, round_trips

strat, switches, rt = run(50)
pos50 = (fg_a < 50).astype(float).shift(1)
print(f"threshold 50: switches={switches} round_trips={rt} hold-BTC days={int(pos50.loc[strat.index].sum())} cash days={int((1-pos50.loc[strat.index]).sum())}")
spy_px = pd.read_csv(os.path.join(BASE, "..", "r69", "SPY_daily.csv"), index_col=0, parse_dates=True)["Adj Close"]
# SPY on the BTC calendar (365 d/yr): ffill prices to BTC dates, weekend return = 0.
# Sharpe annualized with sqrt(365) on this calendar == sqrt(252) on trading days
# (mean and std scale by the same 252/365 factor), so both legs use 365.
spy_px_cal = spy_px.reindex(strat.index, method="ffill")
spy_a = spy_px_cal.pct_change().dropna()
spy_a = spy_a.loc[strat.index.intersection(spy_a.index)]
strat = strat.loc[spy_a.index]
print(f"strategy daily obs: {len(strat)}  split date (80%): {strat.index[int(len(strat)*0.8)].date()}")

res = lib.report("r74-fng-timing", strat, strat, 365, spy_px_cal, spy_a,
                 rt, "2018-02->2026-12", strat_freq=365, spy_freq=365)
# BTC buy-and-hold reference (same window, daily, 365)
btc_bh = btc_a.loc[strat.index]
res["btc_bh"] = {"sharpe": lib.sharpe(btc_bh, 365), "cum": lib.cumret(btc_bh), "maxdd": lib.maxdd(btc_bh)}
# threshold robustness 40/60 (diagnostic only)
for th in (40, 60):
    s2, sw2, rt2 = run(th)
    res[f"robust_th{th}"] = {"sharpe": lib.sharpe(s2, 365), "cum": lib.cumret(s2),
                             "switches": sw2, "round_trips": rt2}
print(json.dumps(res, indent=2, default=str))
with open(os.path.join(BASE, "results_r67.json"), "w") as f:
    json.dump(res, f, indent=2, default=str)
