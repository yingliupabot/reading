"""r24-bool-mom-lowvol: Boolean factor interaction, momentum AND low-vol
(Wang, Rachev & Fabozzi 2026, arXiv:2611.09834). PRE_REGISTER §3d.
Monthly, S&P 500 panel (current constituents; survivorship bias disclosed):
at each month-end, momentum = 12-1m return cross-sectional rank; vol = std of
daily returns over trailing 252 trading days. Long = top momentum decile AND
vol below median; short = bottom momentum decile AND vol above median.
Equal weight within each leg; portfolio = 50% long leg / 50% short leg
(dollar neutral). Execution: first trading day of next month close; monthly
rebalance. Cost 5bps one-way on turnover, deducted on the exec day.
Eligible: >=252 trading days of history and >=150 valid daily returns in the
trailing 252. Missing daily returns for a held stock are filled with 0.
Window: first signal 2007-02, first holding month 2007-03 -> 2026-10-31
(236 complete months; panel ends 2026-11-06, November is partial and excluded).
legs = sum of monthly long+short position entries."""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns
from r23_common import load_adj, CAL, month_ends

panel = pd.read_pickle("panel_close.pkl")
px = panel.reindex(CAL)
print("panel reindexed:", px.shape, px.index.min().date(), "->",
      px.index.max().date())
ret = px.pct_change(fill_method=None)
me = month_ends()
me = me[me <= pd.Timestamp("2026-10-30")]
me_close = px.loc[me]
me_close.index = me_close.index.to_period("M")
hist = px.notna().cumsum()
vol252 = ret.rolling(252).std()
valid252 = ret.notna().rolling(252).sum()

signals = []  # (signal_date, weights Series)
stats = []
for e in me:
    if e < pd.Timestamp("2007-02-28") or e > pd.Timestamp("2026-09-30"):
        continue
    p = e.to_period("M")
    h = hist.loc[e]
    v = valid252.loc[e]
    eligible = (h >= 252) & (v >= 150)
    mom = me_close.loc[p - 1] / me_close.loc[p - 13] - 1
    vol = vol252.loc[e]
    mom_e = mom[eligible & mom.notna()]
    vol_e = vol[eligible & vol.notna() & mom.notna()]
    if len(mom_e) < 100:
        print("WARN few eligible", e.date(), len(mom_e))
        continue
    mom_hi = np.nanpercentile(mom_e.values, 90)
    mom_lo = np.nanpercentile(mom_e.values, 10)
    vol_med = np.nanmedian(vol_e.values)
    longs = mom_e[(mom_e >= mom_hi) & (vol_e < vol_med)].index.tolist()
    shorts = mom_e[(mom_e <= mom_lo) & (vol_e > vol_med)].index.tolist()
    w = pd.Series(0.0, index=px.columns)
    if longs:
        w.loc[longs] = 0.5 / len(longs)
    if shorts:
        w.loc[shorts] = -0.5 / len(shorts)
    signals.append((e, w))
    stats.append((str(e.date()), len(mom_e), len(longs), len(shorts)))
print("signals:", len(signals), "first:", signals[0][0].date(),
      "last:", signals[-1][0].date())
assert len(signals) == 236, len(signals)
print("first month:", stats[0], "| last month:", stats[-1])
print("avg longs:", round(float(np.mean([s[2] for s in stats])), 1),
      "avg shorts:", round(float(np.mean([s[3] for s in stats])), 1),
      "avg eligible:", round(float(np.mean([s[1] for s in stats])), 1))

strat_daily = pd.Series(index=CAL, dtype=float)
cost_day = {}
legs = 0
prev_w = None
turnovers = []
for k, (e, w) in enumerate(signals):
    nxt_month = e + pd.offsets.MonthBegin(1)
    exec_day = CAL[CAL >= nxt_month][0]
    if k + 1 < len(signals):
        nxt_month2 = signals[k + 1][0] + pd.offsets.MonthBegin(1)
        nxt_exec = CAL[CAL >= nxt_month2][0]
    else:
        nxt_exec = pd.Timestamp("2026-10-31")
    days = CAL[(CAL > exec_day) & (CAL <= nxt_exec)]
    legs += int((w != 0).sum())
    if prev_w is not None:
        turnover = float((w - prev_w).abs().sum())
    else:
        turnover = float(w.abs().sum())
    turnovers.append(turnover)
    if turnover > 0:
        cost_day[exec_day] = turnover * 0.0005
    r = (ret.loc[days].fillna(0.0) * w).sum(axis=1)
    strat_daily.loc[days] = r
    prev_w = w
strat_daily = strat_daily.dropna()
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(),
      "->", strat_daily.index.max().date(), "legs:", legs,
      "avg monthly turnover:", round(float(np.mean(turnovers)), 3))
spy = load_adj("SPY")
strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
out = report("r24-bool-mom-lowvol", strat_daily, strat_m, 12, spy, spy_m,
             legs, "2007-03->2026-10")
out["n_signals"] = len(signals)
out["avg_longs"] = round(float(np.mean([s[2] for s in stats])), 1)
out["avg_shorts"] = round(float(np.mean([s[3] for s in stats])), 1)
out["avg_eligible"] = round(float(np.mean([s[1] for s in stats])), 1)
out["avg_turnover"] = round(float(np.mean(turnovers)), 3)
out["screen_dates"] = [str(strat_m.index[0].date()),
                       str(strat_m.index[int(len(strat_m)*0.8)-1].date())]
out["holdout_dates"] = [str(strat_m.index[int(len(strat_m)*0.8)].date()),
                        str(strat_m.index[-1].date())]
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_r24-bool-mom-lowvol.json", "w"), indent=2,
          ensure_ascii=False)
