"""Independent recheck of r924: rebuild weights from cached Yahoo CSVs with
separate code (no import of backtest.py/judge_bt.py), score with gate.judge."""
import json, os
import numpy as np, pandas as pd
import gate
HERE = os.path.dirname(os.path.abspath(__file__))
POOL = ["SPY","QQQ","EFA","EEM","TLT","IEF","GLD","DBC"]
TICK = POOL + ["SHY"]

def load(t):
    df = pd.read_csv(os.path.join(HERE,"_work",f"yahoo_{t}.csv"),
                     index_col=0, parse_dates=True)
    return df[df.index < pd.Timestamp("2026-12-24")]

closes = pd.DataFrame({t: load(t)["Close"] for t in TICK})
opens = pd.DataFrame({t: load(t)["Open"] for t in TICK})
idx = closes["SPY"].dropna().index
closes, opens = closes.reindex(idx), opens.reindex(idx)

# monthly decisions: last trading day of each month
month_last = {}
for d in idx:
    month_last[(d.year, d.month)] = d
decision_days = sorted(month_last.values())

w = pd.DataFrame(0.0, index=idx, columns=TICK)
current = {t: 0.0 for t in TICK}
# precompute scores
roc = {n: closes[POOL].pct_change(n) for n in (21,63,126,252)}
score = (roc[21]+roc[63]+roc[126]+roc[252])/4
roc63 = closes[["SPY","TLT"]].pct_change(63)
dec_set = set(decision_days)
for d in idx:
    if d in dec_set and score.loc[d].notna().all():
        current = {t: 0.0 for t in TICK}
        ranked = score.loc[d].sort_values(ascending=False)
        for t in ranked.index[:3]:
            current[t if ranked[t] > 0 else "SHY"] += 0.40/3
        current[roc63.loc[d].idxmax()] += 0.10
    for t in TICK:
        w.loc[d, t] = current[t]
# daily trend sleeves
for t in ("TLT","GLD"):
    w[t] = w[t] + ((closes[t] > closes[t].rolling(200).mean()).astype(float)*0.075).fillna(0.0)
# month-end last-5 sleeves
by_month = {}
for d in idx:
    by_month.setdefault((d.year,d.month), []).append(d)
last5 = [d for days in by_month.values() for d in days[-5:]]
for t in ("TLT","IEF"):
    w.loc[last5, t] += 0.20

grid = idx[(idx >= pd.Timestamp("2006-01-01"))]
w = w.reindex(grid).fillna(0.0)
close_g, open_g = closes.reindex(grid), opens.reindex(grid)
rf_d, src = gate.load_rf_daily_with_source(None)
rf = pd.Series(rf_d); rf.index = pd.to_datetime(rf.index)
rf = rf.sort_index().reindex(grid, method="ffill").fillna(0.0)
costs = [5.0,5.0,5.0,8.0,5.0,5.0,5.0,20.0,5.0]
out = gate.judge(close_g[TICK].values, w.values,
                 close_g["QQQ"].pct_change().fillna(0.0).values,
                 close_g["SPY"].pct_change().fillna(0.0).values,
                 rf.values, [d.date() for d in grid], "2026-12-18",
                 market="美国ETF", frequency="月频", fixed_names=False,
                 open_=open_g[TICK].values, cash_like=(8,), cost_bps=costs)
main = json.load(open(os.path.join(HERE,"results_r924-photontest-classic-etf.json")))["tier"]
print("recheck grade", out["grade"], "t", out["t"], "main t", main["t"],
      "diff", abs(out["t"]-main["t"]))
json.dump({"id":"r924-photontest-classic-etf","recheck_tier":out,
           "main_t":main["t"],"t_diff":abs(out["t"]-main["t"])},
          open(os.path.join(HERE,"recheck_r924.json"),"w"),
          ensure_ascii=False, indent=1)
