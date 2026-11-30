"""2026-11-04 supplement: rescues R1/R2 + new candidate 4, per SUPPLEMENT_PRE_REGISTER.md.
Same lib conventions as backtest.py. Runs AFTER main results, specs fixed before this run.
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
    n = len(strat); split = int(n * 0.8)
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
    rows, legs = [], 0; prev_w = None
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
        rows.append((dt, float(r[asset]) - cost)); prev_w = w
    s = pd.Series({dt: v for dt, v in rows})
    spy_r = dret["SPY"].reindex(s.index)
    bm = bear_day.reindex(s.index).fillna(False).astype(bool)
    o = report(name, s, spy_r, 252, bm, {"trades_legs": int(legs), "bear_days": int(bm.sum())})
    print(f"  legs={legs} bear_days={int(bm.sum())}")
    return o

# R1: IWM/SPY 126d relmom
px = d[["IWM", "SPY"]].dropna()
r126 = px / px.shift(126) - 1
holder = {}
for i in range(len(px) - 1):
    if pd.isna(r126.iloc[i]).any(): continue
    holder[px.index[i + 1]] = "IWM" if r126.iloc[i]["IWM"] > r126.iloc[i]["SPY"] else "SPY"
daily_timing("r9-iwm-spy-relmom-126d", pd.Series(holder), ["IWM", "SPY"])

# R2: duration momentum + absolute trend filter (winner only if 63d return > 0 else SHY)
px3 = d[["SHY", "IEF", "TLT"]].dropna()
r63b = px3 / px3.shift(63) - 1
holder3 = {}
for i in range(len(px3) - 1):
    if pd.isna(r63b.iloc[i]).any(): continue
    win = r63b.iloc[i].idxmax()
    holder3[px3.index[i + 1]] = win if r63b.iloc[i][win] > 0 else "SHY"
daily_timing("r9-duration-mom-trendfilter", pd.Series(holder3), ["SHY", "IEF", "TLT"])

# Candidate 4: SPY 52-week-high proximity
rollmax = spy.rolling(252).max()
ratio = spy / rollmax
holder4 = {}
for i in range(len(spy) - 1):
    if pd.isna(ratio.iloc[i]): continue
    holder4[spy.index[i + 1]] = "SPY" if ratio.iloc[i] >= 0.95 else "SHY"
daily_timing("r9-spy-52wh", pd.Series(holder4), ["SPY", "SHY"])

with open(BASE + "/results_supplement.json", "w") as f:
    json.dump(results, f, indent=1, ensure_ascii=False)
print("\nDONE")
