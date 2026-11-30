"""r18-triplet: Momentum-Correlation Triplet (BestFolio, Bonherbe 2024).
Pre-registered in PRE_REGISTER.md. Rules:
- Pool 14: SPY, VGK, EWJ, EEM, SCZ, VNQ, RWX, IEF, TLT, TIP, BWX, QQQ, GLD, DBC.
  GLD by elimination (no direct public naming); see PRE_REGISTER.
- Composite momentum score = mean of 3/6/12m total returns (month-end prices).
- Cash filter (default): score must beat BIL's same composite score.
- Top 5 by score; enumerate C(5,3)=10 combos; pick lowest average pairwise
  Pearson correlation of daily returns over trailing 252 trading days;
  equal weight 1/3 each. <3 qualifiers: remainder to BIL.
Month-end signal, next trading day close execution (textbook, r16 convention).
"""
import pandas as pd, numpy as np, json, sys, itertools
sys.path.insert(0, ".")
from lib import report, monthly_returns

def next_td(idx, d):
    i = idx.searchsorted(d, side="right")
    return idx[min(i, len(idx) - 1)]

POOL = ["SPY", "VGK", "EWJ", "EEM", "SCZ", "VNQ", "RWX", "IEF", "TLT", "TIP", "BWX", "QQQ", "GLD", "DBC"]

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

px = {t: load(t) for t in POOL + ["BIL"]}
spy_px = px["SPY"]
me = {t: s.resample("M").last() for t, s in px.items()}
dret = {t: s.pct_change().reindex(spy_px.index).fillna(0.0) for t, s in px.items()}

def score(t, m):
    return float(np.mean([me[t].loc[m] / me[t].shift(n).loc[m] - 1 for n in [3, 6, 12]]))

months = me["SPY"].index
decisions = [m for m in months if m >= pd.Timestamp("2009-01-31") and m <= pd.Timestamp("2026-10-31")]
print("decisions:", len(decisions), decisions[0].date(), "->", decisions[-1].date())
for t in POOL + ["BIL"]:
    print(" ", t, "me start:", me[t].index.min().date(), "score@2009-01:", round(score(t, decisions[0]), 4))

holdings = {}
prev_w = {}
trades = 0
n_qual_hist = []
for m in decisions:
    bil_s = score("BIL", m)
    ranked = sorted(POOL, key=lambda f: score(f, m), reverse=True)
    qual = [f for f in ranked if score(f, m) > bil_s][:5]
    n_qual_hist.append(len(qual))
    if len(qual) >= 3:
        # trailing 252 trading days of daily returns ending at month-end
        end_i = spy_px.index.searchsorted(m, side="right") - 1
        start_i = max(0, end_i - 251)
        window = spy_px.index[start_i:end_i + 1]
        best = None
        best_corr = 1e9
        for combo in itertools.combinations(qual, 3):
            rets = pd.DataFrame({f: dret[f].loc[window] for f in combo})
            cm = rets.corr().values
            avg = (cm.sum() - 3) / 6.0  # mean of 3 off-diagonal pairs
            if avg < best_corr:
                best_corr = avg
                best = combo
        w = {f: 1.0 / 3 for f in best}
    elif len(qual) > 0:
        w = {f: 1.0 / 3 for f in qual}
        w["BIL"] = 1.0 - len(qual) / 3.0
    else:
        w = {"BIL": 1.0}
    keys = set(prev_w) | set(w)
    trades += sum(1 for k in keys if abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) > 1e-9)
    holdings[m] = w
    prev_w = w
print("trades (weight-change legs):", trades, "| qual counts:", pd.Series(n_qual_hist).value_counts().to_dict())

strat_daily = pd.Series(index=spy_px.index, dtype=float)
cost_day = {}
prev_w = {}
dec_sorted = sorted(holdings)
for i, m in enumerate(dec_sorted):
    w = holdings[m]
    keys = set(prev_w) | set(w)
    buys = sum(max(w.get(k, 0.0) - prev_w.get(k, 0.0), 0.0) for k in keys)
    sells = sum(max(prev_w.get(k, 0.0) - w.get(k, 0.0), 0.0) for k in keys)
    exec_day = next_td(spy_px.index, m)
    cost_day[exec_day] = (buys + sells) * 0.0005
    nxt_m = dec_sorted[i + 1] if i + 1 < len(dec_sorted) else pd.Timestamp("2026-11-30")
    nxt_exec = next_td(spy_px.index, nxt_m)
    days = spy_px.index[(spy_px.index > exec_day) & (spy_px.index <= nxt_exec)]
    for d in days:
        strat_daily.loc[d] = sum(wi * dret[f].loc[d] for f, wi in w.items())
    prev_w = w
strat_daily = strat_daily.dropna()
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c

strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy_px.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
print("months:", len(strat_m))

out = report("r18-triplet", strat_daily, strat_m, 12, spy_px, spy_m, trades,
             "2009-01->2026-11")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_triplet.json", "w"), indent=2, ensure_ascii=False)
