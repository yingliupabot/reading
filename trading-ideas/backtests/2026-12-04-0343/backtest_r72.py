"""r72 Wikipedia attention timing: pageviews up -> short SPY next week. See PRE_REGISTER_r65.md."""
import pandas as pd, numpy as np, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

BASE = os.path.dirname(os.path.abspath(__file__))
PROBES = os.path.join(BASE, "..", "..", "probes")
ARTICLES = ["Dow_Jones_Industrial_Average","SP_500","Stock_market_crash",
            "Recession","Bear_market","Financial_crisis"]  # file stems (S&P_500 saved as SP_500)

daily = None
for a in ARTICLES:
    with open(os.path.join(PROBES, f"wiki_{a}.json")) as f:
        j = json.load(f)
    s = pd.Series({pd.Timestamp(it["timestamp"][:8]): it["views"] for it in j})
    s.index = pd.to_datetime(s.index)
    daily = s if daily is None else daily.add(s, fill_value=0)
daily = daily.sort_index()
print(f"pageviews days: {len(daily)}  first={daily.index[0].date()} last={daily.index[-1].date()}  "
      f"mean={daily.mean():.0f} min={daily.min()} max={daily.max()}")
assert daily.index[0] == pd.Timestamp("2015-07-01") and daily.index[-1] == pd.Timestamp("2026-11-30")

weekly = daily.resample("W-SUN").mean()
print(f"weeks: {len(weekly)}  first={weekly.index[0].date()} last={weekly.index[-1].date()}")
sig = pd.Series(np.nan, index=weekly.index)
for i in range(3, len(weekly)):
    prev3 = weekly.iloc[i-3:i].mean()
    sig.iloc[i] = -1 if weekly.iloc[i] - prev3 > 0 else 1
sig = sig.dropna()
print(f"signal weeks: {len(sig)}  long={(sig==1).sum()} short={(sig==-1).sum()}")

spy_px = pd.read_csv(os.path.join(BASE, "..", "r69", "SPY_daily.csv"), index_col=0, parse_dates=True)["Adj Close"]
spy_d = spy_px.pct_change().dropna()

exec_dates, signs = [], []
for wk_end, s in sig.items():
    monday = wk_end + pd.Timedelta(days=1)
    pos = spy_d.index.searchsorted(pd.Timestamp(monday))
    if pos >= len(spy_d):
        break
    exec_dates.append(spy_d.index[pos])
    signs.append(int(s))
exec_dates = pd.DatetimeIndex(exec_dates)
print(f"executions: {len(exec_dates)} first={exec_dates[0].date()} last={exec_dates[-1].date()}")
flips = sum(1 for a, b in zip(signs, signs[1:]) if a != b)
print(f"flips: {flips}")

sign_series = pd.Series(signs, index=exec_dates)
pos_daily = pd.Series(np.nan, index=spy_d.index)
for d in spy_d.index:
    prior = sign_series[sign_series.index < d]
    if len(prior):
        pos_daily.loc[d] = prior.iloc[-1]
pos_daily = pos_daily.dropna()
strat_daily = pos_daily * spy_d.loc[pos_daily.index]
COST_FLIP = 0.001
prev = None
for d in strat_daily.index:
    s = pos_daily.loc[d]
    if prev is not None and s != prev:
        strat_daily.loc[d] -= COST_FLIP
    prev = s
round_trips = (flips + 1) // 2
print(f"round trips (entries/2): {round_trips}  daily obs: {len(strat_daily)}")

wk_rets, wk_spy = [], []
for i in range(len(exec_dates) - 1):
    d0, d1 = exec_dates[i], exec_dates[i+1]
    seg = spy_px.loc[d0:d1]
    r = seg.iloc[-1] / seg.iloc[0] - 1
    wk_rets.append(signs[i] * r - (COST_FLIP if i > 0 and signs[i] != signs[i-1] else 0.0))
    wk_spy.append(r)
strat_w = pd.Series(wk_rets, index=exec_dates[:-1])
spy_w = pd.Series(wk_spy, index=exec_dates[:-1])
print(f"weekly obs: {len(strat_w)}  split week (80%): {strat_w.index[int(len(strat_w)*0.8)].date()}")

res = lib.report("r72-wiki-attention-timing", strat_daily, strat_w, 52, spy_px, spy_w,
                 round_trips, "2015-07->2026-11")
print(json.dumps(res, indent=2, default=str))
with open(os.path.join(BASE, "results_r65.json"), "w") as f:
    json.dump(res, f, indent=2, default=str)
