"""2026-11-02 new-idea backtests. Pre-registered in PRE_REGISTER.md BEFORE running.
Uses common/lib.py conventions: cost 5bps one-way on drift-adjusted turnover,
Sharpe rf=0 x sqrt(12), baseline = contemporaneous SPY buy-and-hold, 80/20 split
by holding-month count, bear month = any trading day in month with SPY drawdown
from running peak >= 20% (daily SPY series from 1993-01-29).
"""
import pandas as pd, numpy as np, json, sys, os
sys.path.insert(0, os.path.expanduser("~/workspace/goals/idea-catalog/hidden_files/2026-11-02-daily-digging/common"))
from lib import load, segment_report, monthly_weights_sim

BASE = os.path.expanduser("~/workspace/goals/idea-catalog/hidden_files/2026-11-02-daily-digging")
d, me = load()
print("daily:", d.index[0].date(), "->", d.index[-1].date(), len(d))
print("monthend:", me.index[0].date(), "->", me.index[-1].date(), len(me))

# monthly returns (holding-month return = month-end to month-end change)
mret = me.pct_change()
# daily returns for vol window
dret = d.pct_change()

# bear month mask, indexed by me index (month-end Timestamp)
spy = d["SPY"].dropna()
dd = spy / spy.cummax() - 1.0
bear_day = dd <= -0.20
bear_periods = set(bear_day[bear_day].index.to_period("M"))
bear_month = pd.Series([p in bear_periods for p in me.index.to_period("M")], index=me.index)
print("bear months:", int(bear_month.sum()))

def run(name, target_w, assets):
    """target_w: DataFrame holding months x assets (weights decided at prior month-end).
    assets: columns present in mret."""
    rets = mret[assets]
    net, legs, nreb = monthly_weights_sim(target_w, rets)
    spy_r = mret["SPY"].reindex(net.index)
    bm = bear_month.reindex(net.index).fillna(False).astype(bool)
    n = len(net)
    split = int(n * 0.8)
    rep = segment_report(name, net, spy_r, 12, bm, split)
    out = {"strategy": name, "n_months": n, "split_idx": split,
           "selection_range": [str(net.index[0].date()), str(net.index[split-1].date())],
           "holdout_range": [str(net.index[split].date()), str(net.index[-1].date())],
           "trades_legs": int(legs), "n_rebalances": int(nreb),
           "bear_months_in_window": int(bm.sum()),
           "segments": rep}
    print(f"\n=== {name} ===")
    print(f"window {net.index[0].date()} -> {net.index[-1].date()}  n={n} split@{split} "
          f"sel->{net.index[split-1].date()} hol->{net.index[split].date()} legs={legs} bear_months={int(bm.sum())}")
    for k, v in rep.items():
        print(f"  {k}: strat_sharpe={v['strategy_sharpe']} spy_sharpe={v['spy_sharpe']} gate={v['gate']} "
              f"pass={v['pass']} strat_cum={v['strategy_cumret_pct']}% spy_cum={v['spy_cumret_pct']}% "
              f"strat_maxdd={v['strategy_maxdd_pct']}% n={v['n']}")
    net.to_csv(f"{BASE}/{name}/net_returns.csv")
    target_w.to_csv(f"{BASE}/{name}/target_weights.csv")
    return out

results = {}

# ---- 1. GTAA absolute momentum ----
gtaa_assets = ["SPY", "EFA", "IEF", "VNQ", "DBC"]
cash = "SHY"
cols = gtaa_assets + [cash]
sma10 = me[gtaa_assets].rolling(10).mean()
# signal month s: all 5 have SMA10; holding month = next month-end in me index
sig_idx = [i for i in range(len(me)) if sma10.iloc[i].notna().all()]
first_sig = sig_idx[0]
print("GTAA first signal month-end:", me.index[first_sig].date())
rows = {}
for i in sig_idx[:-1]:  # last signal month has no next holding month in sample (Oct 2026 signal -> Nov holding, out of sample)
    s = me.index[i]; h = me.index[i+1]
    held = [a for a in gtaa_assets if me[a].iloc[i] > sma10[a].iloc[i]]
    w = {a: (1.0/len(held) if a in held else 0.0) for a in gtaa_assets}
    w[cash] = 0.0 if held else 1.0
    rows[h] = w
tw = pd.DataFrame(rows).T[cols]
results["r7-gtaa-absolute-momentum"] = run("01-gtaa", tw, cols)

# ---- 2. Unlevered inverse-vol ----
inv_assets = ["SPY", "TLT", "GLD", "EFA"]
# signal month s: all 4 have >=63 daily returns up to me date s
rows = {}
for i in range(len(me)):
    s = me.index[i]
    sig = {}
    ok = True
    for a in inv_assets:
        r = dret[a].dropna()
        r = r[r.index <= s]
        if len(r) < 63:
            ok = False; break
        sig[a] = float(r.iloc[-63:].std(ddof=1) * np.sqrt(252))
    if not ok:
        continue
    if i+1 >= len(me):
        break
    h = me.index[i+1]
    inv = {a: 1.0/sig[a] for a in inv_assets}
    tot = sum(inv.values())
    rows[h] = {a: inv[a]/tot for a in inv_assets}
tw2 = pd.DataFrame(rows).T[inv_assets]
print("InvVol first holding month:", tw2.index[0].date())
results["r7-invvol-unlevered"] = run("02-invvol-unlevered", tw2, inv_assets)

# ---- 3. Permanent portfolio equal weight ----
pp_assets = ["SPY", "TLT", "GLD", "SHY"]
first = me[pp_assets].dropna().index[0]  # first month-end all 4 exist (2004-11)
pos = list(me.index).index(first)
hold_idx = me.index[pos+1:]  # holdings start the month after first common month-end
tw3 = pd.DataFrame(0.25, index=hold_idx, columns=pp_assets)
print("PP first holding month:", hold_idx[0].date())
results["r7-permanent-portfolio"] = run("03-permanent-portfolio", tw3, pp_assets)

with open(f"{BASE}/results.json", "w") as f:
    json.dump(results, f, indent=2)
print("\nwrote results.json")
