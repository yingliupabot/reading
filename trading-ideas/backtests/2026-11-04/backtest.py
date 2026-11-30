"""2026-11-04 daily digging. Pre-registered in PRE_REGISTER.md BEFORE running.
Reuses 11-03 Yahoo Adj Close (daily to 2026-10-30) + fresh IWM same method.
lib.py conventions: cost 5bps one-way x |dw| sum, Sharpe rf=0, baseline =
contemporaneous SPY buy-and-hold, 80/20 split by holding-period count,
bear = SPY drawdown >= 20% (daily close basis; weekly = any day in week).
"""
import pandas as pd, numpy as np, json, os, sys
sys.path.insert(0, os.path.expanduser("~/workspace/goals/idea-catalog/hidden_files/2026-11-04-daily-digging"))
from lib import segment_report

BASE = os.path.expanduser("~/workspace/goals/idea-catalog/hidden_files/2026-11-04-daily-digging")
d = pd.read_csv(BASE + "/prices_daily.csv", index_col=0, parse_dates=True)
iwm = pd.read_csv(BASE + "/iwm_daily.csv", index_col=0, parse_dates=True)
d["IWM"] = iwm["IWM"]
dret = d.pct_change()

spy = d["SPY"].dropna()
dd = spy / spy.cummax() - 1.0
bear_day = (dd <= -0.20)

results = {}
def report(name, strat, spy_r, freq, bear_mask, extra=None):
    n = len(strat)
    split = int(n * 0.8)
    rep = segment_report(name, strat, spy_r, freq, bear_mask, split)
    out = {"n": n, "split_idx": split,
           "selection_range": [str(strat.index[0].date()), str(strat.index[split-1].date())],
           "holdout_range": [str(strat.index[split].date()), str(strat.index[-1].date())],
           "segments": rep}
    if extra: out.update(extra)
    results[name] = out
    print(f"\n=== {name} === n={n} split@{split} sel->{strat.index[split-1].date()} hol->{strat.index[split].date()}")
    for k, v in rep.items():
        print(f"  {k}: strat={v['strategy_sharpe']} spy={v['spy_sharpe']} gate={v['gate']} pass={v['pass']} "
              f"strat_cum={v['strategy_cumret_pct']}% spy_cum={v['spy_cumret_pct']}% "
              f"strat_dd={v['strategy_maxdd_pct']}% spy_dd={v['spy_maxdd_pct']}% n={v['n']}")
    if extra: print("  extra:", extra)
    return out

def daily_timing(name, holder, assets):
    """holder: Series of asset held each day (decided at prior close). Returns net series."""
    rows, legs = [], 0
    prev_w = None
    sub = dret[assets].dropna(how="all")
    for dt, asset in holder.items():
        if dt not in sub.index: continue
        r = sub.loc[dt]
        if pd.isna(r[asset]): continue
        w = pd.Series(0.0, index=assets); w[asset] = 1.0
        if prev_w is None:
            cost = 0.0005 * 1.0; legs += int((w != 0).sum())
        else:
            cost = 0.0005 * float((w - prev_w).abs().sum())
            legs += int(((w - prev_w).abs() > 1e-12).sum())
        rows.append((dt, float(r[asset]) - cost))
        prev_w = w
    s = pd.Series({dt: v for dt, v in rows})
    spy_r = dret["SPY"].reindex(s.index)
    bm = bear_day.reindex(s.index).fillna(False).astype(bool)
    o = report(name, s, spy_r, 252, bm, {"trades_legs": int(legs), "bear_days": int(bm.sum())})
    print(f"  legs={legs} bear_days={int(bm.sum())}")
    return o

# ---------- 1. weekly down-week bounce ----------
# weekly closes: last trading day per Mon-Fri week
wk_spy = spy.resample("W-FRI").last().dropna()
wk_shy = d["SHY"].resample("W-FRI").last().dropna()
wk = pd.DataFrame({"SPY": wk_spy, "SHY": wk_shy}).dropna()
wkret = wk.pct_change()
# signal at week t close -> hold week t+1; start 2002-08 (first full weeks after SHY listing)
rows, legs = [], 0
prev_w = None
hold_asset = {}
for i in range(len(wk) - 1):
    t = wk.index[i]; h = wk.index[i + 1]
    if t < pd.Timestamp("2002-08-01"): continue
    asset = "SPY" if wkret.loc[t, "SPY"] < 0 else "SHY"
    hold_asset[h] = asset
for h, asset in hold_asset.items():
    w = 1.0 if asset == "SPY" else 0.0
    wv = np.array([w, 1 - w])
    if prev_w is None:
        cost = 0.0005 * 1.0; legs += int((wv != 0).sum())
    else:
        cost = 0.0005 * float(np.abs(wv - prev_w).sum())
        legs += int((np.abs(wv - prev_w) > 1e-12).sum())
    r = wkret.loc[h, asset]
    if pd.isna(r): prev_w = wv; continue
    rows.append((h, float(r) - cost)); prev_w = wv
ws = pd.Series({dt: v for dt, v in rows})
spy_w = wkret["SPY"].reindex(ws.index)
# bear week: any trading day in that Mon-Fri week with daily DD <= -20%
bear_week = {}
for w_end in ws.index:
    week_days = bear_day[(bear_day.index > w_end - pd.Timedelta(days=7)) & (bear_day.index <= w_end)]
    bear_week[w_end] = bool(week_days.any())
bm_w = pd.Series(bear_week)
o = report("r9-weekly-downweek-bounce", ws, spy_w, 52, bm_w,
           {"trades_legs": int(legs), "bear_weeks": int(bm_w.sum()),
            "down_weeks": int(sum(1 for a in hold_asset.values() if a == "SPY"))})
print(f"  legs={legs} bear_weeks={int(bm_w.sum())} spy_holding_weeks={int(sum(1 for a in hold_asset.values() if a=='SPY'))}")

# ---------- 2. IWM/SPY 63d relmom (daily) ----------
mom = {}
px = d[["IWM", "SPY"]].dropna()
r63 = px / px.shift(63) - 1
holder = {}
for i in range(len(px) - 1):
    if pd.isna(r63.iloc[i]).any(): continue
    holder[px.index[i + 1]] = "IWM" if r63.iloc[i]["IWM"] > r63.iloc[i]["SPY"] else "SPY"
daily_timing("r9-iwm-spy-relmom", pd.Series(holder), ["IWM", "SPY"])

# ---------- 3. duration momentum 63d (daily) ----------
px3 = d[["SHY", "IEF", "TLT"]].dropna()
r63b = px3 / px3.shift(63) - 1
holder3 = {}
for i in range(len(px3) - 1):
    if pd.isna(r63b.iloc[i]).any(): continue
    holder3[px3.index[i + 1]] = r63b.iloc[i].idxmax()
daily_timing("r9-duration-mom", pd.Series(holder3), ["SHY", "IEF", "TLT"])

with open(BASE + "/results.json", "w") as f:
    json.dump(results, f, indent=1, ensure_ascii=False)
print("\nDONE")
