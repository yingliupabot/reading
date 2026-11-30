"""r24-hqm-top50: Quantitative Momentum HQM Top-50 (Gray & Vogel 2016).
PRE_REGISTER §3e.
Monthly, S&P 500 panel (current constituents; survivorship bias disclosed):
at each month-end, for each eligible stock compute the cross-sectional
percentile ranks of 1-year, 6-month and 1-month returns; HQM = mean of the
three percentiles; hold the top 50 equal weight. Monthly rebalance, execution
first trading day of next month close. Cost 5bps one-way on turnover,
deducted on the exec day. Eligible: >=252 trading days of history.
Missing daily returns for a held stock are filled with 0.
Window: first signal 2007-01, first holding month 2007-02 -> 2026-10-31
(237 complete months; panel ends 2026-11-06, November is partial and
excluded). legs = 50 x months."""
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

signals = []
stats = []
for e in me:
    if e < pd.Timestamp("2007-01-31") or e > pd.Timestamp("2026-09-30"):
        continue
    p = e.to_period("M")
    h = hist.loc[e]
    eligible = (h >= 252)
    r1y = me_close.loc[p] / me_close.loc[p - 12] - 1
    r6m = me_close.loc[p] / me_close.loc[p - 6] - 1
    r1m = me_close.loc[p] / me_close.loc[p - 1] - 1
    df = pd.DataFrame({"r1y": r1y, "r6m": r6m, "r1m": r1m})
    df = df[eligible & df.notna().all(axis=1)]
    if len(df) < 100:
        print("WARN few eligible", e.date(), len(df))
        continue
    pct = df.rank(pct=True)
    hqm = pct.mean(axis=1)
    top50 = hqm.sort_values(ascending=False).head(50).index.tolist()
    w = pd.Series(0.0, index=px.columns)
    w.loc[top50] = 1.0 / len(top50)
    signals.append((e, w))
    stats.append((str(e.date()), len(df), len(top50)))
print("signals:", len(signals), "first:", signals[0][0].date(),
      "last:", signals[-1][0].date())
assert len(signals) == 237, len(signals)
print("first month:", stats[0], "| last month:", stats[-1])
print("avg eligible:", round(float(np.mean([s[1] for s in stats])), 1))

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
    turnover = float((w - prev_w).abs().sum()) if prev_w is not None \
        else float(w.abs().sum())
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
out = report("r24-hqm-top50", strat_daily, strat_m, 12, spy, spy_m, legs,
             "2007-02->2026-10")
out["n_signals"] = len(signals)
out["avg_eligible"] = round(float(np.mean([s[1] for s in stats])), 1)
out["avg_turnover"] = round(float(np.mean(turnovers)), 3)
out["screen_dates"] = [str(strat_m.index[0].date()),
                       str(strat_m.index[int(len(strat_m)*0.8)-1].date())]
out["holdout_dates"] = [str(strat_m.index[int(len(strat_m)*0.8)].date()),
                        str(strat_m.index[-1].date())]
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_r24-hqm-top50.json", "w"), indent=2,
          ensure_ascii=False)
