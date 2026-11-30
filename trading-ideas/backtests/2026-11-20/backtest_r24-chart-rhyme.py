"""r24-chart-rhyme: Chart Rhyme historical chart nearest-neighbour retrieval
(Chen, Liu, Wu, Zhou 2026, arXiv:2611.23723) — DAILY-CLOSE APPROXIMATION.
PRE_REGISTER §3g.
Weekly formation on Fridays: for each stock, the trailing 20-trading-day
normalised log-price path (z-scored) is the chart. Library = the trailing 104
weeks of Friday charts (each chart's realised 5-day forward return is known
by formation time — no look-ahead). For each query chart, the k=1000 nearest
library charts by Euclidean distance on the z-scored path (equivalent to
correlation ranking); predicted 5-day return = mean realised forward return
of the 1000 neighbours. Long the top predicted decile, short the bottom
decile, equal weight, dollar neutral 50/50, hold 5 trading days, weekly
rebalance. Execution: next trading day (Monday) close; cost 5bps one-way on
turnover, deducted on the exec day.
Approximation disclosed: the paper encodes chart images with a visual encoder
(DINOv2); this round uses 20-day normalised price-path distances instead
(same mechanism — cross-stock chart-shape neighbours -> mean reversion — but
numbers are not expected to reproduce the paper's Sharpe 2.81/6.37). Volume
shape is omitted (panel_close.pkl has no volume).
Panel = current S&P 500 constituents (survivorship bias disclosed).
Window: first formation 2008-01-04 (105th Friday) -> last formation
2026-10-30; ~980 weekly formations. legs = sum of weekly long+short
position entries. Native frequency for screen/holdout: weekly (52).
Set env NFORM to limit formations (smoke test)."""
import pandas as pd, numpy as np, json, sys, os, time
sys.path.insert(0, ".")
from lib import report
from r23_common import load_adj, CAL

t_start = time.time()
panel = pd.read_pickle("panel_close.pkl")
px = panel.reindex(CAL)
closes = px.values.astype(float)  # (n_days, 516), trading days only
logc = np.log(closes)
idx = {d: i for i, d in enumerate(CAL)}
fridays = CAL[CAL.weekday == 4]
print("fridays:", len(fridays), fridays[0].date(), "->", fridays[-1].date())

# precompute per-Friday z-scored paths and 5-day forward returns
nF = len(fridays)
Zlist = []    # (516, 20) float32, NaN rows invalid
FWDlist = []  # (516,) float32
fidx = np.array([idx[d] for d in fridays])
for fi in fidx:
    if fi < 19 or fi + 5 >= closes.shape[0]:
        Zlist.append(np.full((closes.shape[1], 20), np.nan, dtype=np.float32))
        FWDlist.append(np.full(closes.shape[1], np.nan, dtype=np.float32))
        continue
    seg = logc[fi - 19:fi + 1, :]           # (20, 516)
    seg = seg - seg[0:1, :]
    with np.errstate(all="ignore"):
        mu = np.nanmean(seg, axis=0)
        sd = np.nanstd(seg, axis=0)
    valid = (~np.isnan(seg).any(axis=0)) & (sd > 1e-8)
    Z = np.full((seg.shape[1], 20), np.nan, dtype=np.float32)
    Z[valid] = ((seg - mu) / sd).T[valid]
    Zlist.append(Z)
    fwd = closes[fi + 5, :] / closes[fi, :] - 1
    FWDlist.append(fwd.astype(np.float32))
print("precompute done in", round(time.time() - t_start, 1), "s")

NFORM = int(os.environ.get("NFORM", "0"))
first_i = 104
last_i = int(np.where(fridays <= pd.Timestamp("2026-10-30"))[0][-1])
form_idx = list(range(first_i, last_i + 1))
if NFORM:
    form_idx = form_idx[:NFORM]
print("formations:", len(form_idx), fridays[form_idx[0]].date(), "->",
      fridays[form_idx[-1]].date())

ret_df = px.pct_change(fill_method=None)  # daily returns, trading days
strat_daily = pd.Series(index=CAL, dtype=float)
cost_day = {}
legs = 0
week_stats = []
prev_w = None
K = 1000
for n, i in enumerate(form_idx):
    F = fridays[i]
    # library: trailing 104 Fridays (i-104 .. i-1)
    libZ = np.concatenate([Zlist[j] for j in range(i - 104, i)])
    libF = np.concatenate([FWDlist[j] for j in range(i - 104, i)])
    lib_ok = ~np.isnan(libZ).any(axis=1) & ~np.isnan(libF)
    L = libZ[lib_ok].astype(np.float32)
    LF = libF[lib_ok]
    Q = Zlist[i]
    q_ok = ~np.isnan(Q).any(axis=1)
    Qv = Q[q_ok].astype(np.float32)
    # nearest neighbours by correlation (z-scored paths: dist^2 = 40 - 2*S)
    S = Qv @ L.T
    top = np.argpartition(-S, K, axis=1)[:, :K]
    with np.errstate(all="ignore"):
        pred = np.array([np.nanmean(LF[row]) for row in top])
    ok = ~np.isnan(pred)
    tickers = np.array(px.columns)[q_ok][ok]
    pred = pred[ok]
    hi = np.percentile(pred, 90)
    lo = np.percentile(pred, 10)
    longs = tickers[pred >= hi].tolist()
    shorts = tickers[pred <= lo].tolist()
    w = pd.Series(0.0, index=px.columns)
    if longs:
        w.loc[longs] = 0.5 / len(longs)
    if shorts:
        w.loc[shorts] = -0.5 / len(shorts)
    # execution: next trading day after Friday, at close
    exec_day = CAL[CAL > F][0]
    if n + 1 < len(form_idx):
        next_exec = CAL[CAL > fridays[form_idx[n + 1]]][0]
    else:
        next_exec = pd.Timestamp("2026-11-06")
    days = CAL[(CAL > exec_day) & (CAL <= next_exec)]
    legs += int((w != 0).sum())
    turnover = float((w - prev_w).abs().sum()) if prev_w is not None \
        else float(w.abs().sum())
    if turnover > 0:
        cost_day[exec_day] = turnover * 0.0005
    r = (ret_df.loc[days].fillna(0.0) * w.values).sum(axis=1)
    strat_daily.loc[days] = r.values
    prev_w = w
    week_stats.append({"friday": str(F.date()), "n_query": int(len(pred)),
                       "n_long": len(longs), "n_short": len(shorts),
                       "pred_mean": round(float(np.mean(pred)), 4),
                       "pred_p90": round(float(hi), 4),
                       "pred_p10": round(float(lo), 4),
                       "turnover": round(turnover, 3)})
    if (n + 1) % 100 == 0:
        print(f"  {n+1}/{len(form_idx)} formations, "
              f"{round(time.time()-t_start,1)}s", flush=True)
strat_daily = strat_daily.dropna()
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(),
      "->", strat_daily.index.max().date(), "legs:", legs,
      "elapsed:", round(time.time() - t_start, 1), "s")
print("week stats first/last:", week_stats[0], week_stats[-1])
print("avg longs:", round(float(np.mean([s['n_long'] for s in week_stats])), 1),
      "avg shorts:", round(float(np.mean([s['n_short'] for s in week_stats])), 1))

spy = load_adj("SPY")
from lib import weekly_returns
strat_w = weekly_returns(strat_daily)
spy_w = weekly_returns(spy.pct_change().loc[strat_daily.index])
common = strat_w.index.intersection(spy_w.index)
strat_w, spy_w = strat_w.loc[common], spy_w.loc[common]
out = report("r24-chart-rhyme", strat_daily, strat_w, 52, spy, spy_w, legs,
             "2008-01->2026-11")
out["n_formations"] = len(form_idx)
out["avg_longs"] = round(float(np.mean([s['n_long'] for s in week_stats])), 1)
out["avg_shorts"] = round(float(np.mean([s['n_short'] for s in week_stats])), 1)
out["screen_dates"] = [str(strat_w.index[0].date()),
                       str(strat_w.index[int(len(strat_w)*0.8)-1].date())]
out["holdout_dates"] = [str(strat_w.index[int(len(strat_w)*0.8)].date()),
                        str(strat_w.index[-1].date())]
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_r24-chart-rhyme.json", "w"), indent=2,
          ensure_ascii=False)
json.dump(week_stats, open("week_stats_r24-chart-rhyme.json", "w"), indent=2)
np.save("pred_matrix_r24-chart-rhyme.npy",
        np.array([s["pred_mean"] for s in week_stats], dtype=float))
