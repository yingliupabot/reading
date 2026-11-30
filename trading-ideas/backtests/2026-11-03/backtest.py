"""2026-11-03 rescue batch. Pre-registered in PRE_REGISTER.md BEFORE running.
Reuses 11-02 Yahoo Adj Close (daily to 2026-10-30, monthend to 2026-10-31),
lib.py conventions: cost 5bps one-way, Sharpe rf=0, baseline = contemporaneous
SPY buy-and-hold, 80/20 split by holding-period count, bear = SPY DD >= 20%.
"""
import pandas as pd, numpy as np, json, os, sys
sys.path.insert(0, os.path.expanduser("~/workspace/goals/idea-catalog/hidden_files/2026-11-03-daily-digging"))
from lib import sharpe, cumret, maxdd, segment_report, monthly_weights_sim

BASE = os.path.expanduser("~/workspace/goals/idea-catalog/hidden_files/2026-11-03-daily-digging")
d = pd.read_csv(BASE + "/prices_daily.csv", index_col=0, parse_dates=True)
me = pd.read_csv(BASE + "/prices_monthend.csv", index_col=0, parse_dates=True)
dret = d.pct_change()
mret = me.pct_change()

spy_daily = d["SPY"].dropna()
dd = spy_daily / spy_daily.cummax() - 1.0
bear_day = dd <= -0.20
bear_periods = set(bear_day[bear_day].index.to_period("M"))
bear_month = pd.Series([p in bear_periods for p in me.index.to_period("M")], index=me.index)

results = {}
def report(name, strat, spy, freq, bear_mask):
    n = len(strat)
    split = int(n * 0.8)
    rep = segment_report(name, strat, spy, freq, bear_mask, split)
    out = {"n": n, "split_idx": split,
           "selection_range": [str(strat.index[0].date()), str(strat.index[split-1].date())],
           "holdout_range": [str(strat.index[split].date()), str(strat.index[-1].date())],
           "segments": rep}
    results[name] = out
    print(f"\n=== {name} === n={n} split@{split} sel->{strat.index[split-1].date()} hol->{strat.index[split].date()}")
    for k, v in rep.items():
        print(f"  {k}: strat={v['strategy_sharpe']} spy={v['spy_sharpe']} gate={v['gate']} pass={v['pass']} "
              f"strat_cum={v['strategy_cumret_pct']}% spy_cum={v['spy_cumret_pct']}% "
              f"strat_dd={v['strategy_maxdd_pct']}% spy_dd={v['spy_maxdd_pct']}% n={v['n']}")
    return out

# ---------- 1. TOM fill TLT (daily) ----------
spy_days = spy_daily.index
# TOM day: last trading day of its month OR among first 3 trading days of its month
by_month = {}
for dt in spy_days:
    by_month.setdefault(dt.to_period("M"), []).append(dt)
tom = set()
for p, days in by_month.items():
    days = sorted(days)
    tom.add(days[-1])
    for x in days[:3]:
        tom.add(x)
rows, legs = [], 0
prev_w = None
for dt in spy_days:
    if dt < pd.Timestamp("1993-02-01") or dt > pd.Timestamp("2026-10-30"):
        continue
    w_spy = 1.0 if dt in tom else 0.0
    w = np.array([w_spy, 1 - w_spy])
    if prev_w is None:
        cost = 0.0005 * 1.0; legs += int((w != 0).sum())
    else:
        cost = 0.0005 * float(np.abs(w - prev_w).sum())
        legs += int((np.abs(w - prev_w) > 1e-12).sum())
    r_spy, r_tlt = dret.loc[dt, "SPY"], dret.loc[dt, "TLT"]
    if pd.isna(r_spy) or pd.isna(r_tlt):
        prev_w = w; continue
    rows.append((dt, w_spy * r_spy + (1 - w_spy) * r_tlt - cost))
    prev_w = w
tom_s = pd.Series({dt: v for dt, v in rows})
spy_s = dret["SPY"].reindex(tom_s.index)
bm = bear_day.reindex(tom_s.index).fillna(False).astype(bool)
o = report("r8-tom-fill-tlt", tom_s, spy_s, 252, bm)
o["trades_legs"] = int(legs); o["bear_days"] = int(bm.sum())
print(f"  legs={legs} bear_days={int(bm.sum())}")

# ---------- monthly helpers ----------
def holding_months(first_signal_idx_min=None):
    """Return list of (signal_pos, holding_pos) over me index where holding is next month-end."""
    pairs = []
    for i in range(len(me) - 1):
        pairs.append((i, i + 1))
    return pairs

def monthly_report(name, target_w, assets):
    rets = mret[assets]
    # drop holding months with any NaN return among assets used
    tw = target_w.dropna()
    tw = tw[rets.reindex(tw.index).notna().all(axis=1)]
    net, legs, nreb = monthly_weights_sim(tw, rets)
    spy_r = mret["SPY"].reindex(net.index)
    bm = bear_month.reindex(net.index).fillna(False).astype(bool)
    o = report(name, net, spy_r, 12, bm)
    o["trades_legs"] = int(legs); o["n_rebalances"] = int(nreb); o["bear_months"] = int(bm.sum())
    print(f"  legs={legs} rebalances={nreb} bear_months={int(bm.sum())}")
    return o

# ---------- 2. GTAA score ----------
assets5 = ["SPY", "EFA", "IEF", "VNQ", "DBC"]
tw_rows = {}
for i in range(9, len(me) - 1):
    win = me.iloc[i-9:i+1][assets5]
    if win.isna().any().any():  # require full 10 closes; pandas mean would skip NaN and fake early signals
        continue
    s = me.iloc[i]
    sma = me.iloc[i-9:i+1][assets5].mean()
    e = ((s[assets5] / sma - 1) / 0.10).clip(0, 1)
    w = {a: float(e[a]) / 5.0 for a in assets5}
    w["SHY"] = 1.0 - sum(w.values())
    tw_rows[me.index[i+1]] = w
tw = pd.DataFrame(tw_rows).T
monthly_report("r8-gtaa-score", tw, assets5 + ["SHY"])

# ---------- 3. relmom 3m ----------
tw_rows = {}
for i in range(3, len(me) - 1):
    if me.iloc[i][["SPY", "TLT"]].isna().any() or me.iloc[i-3][["SPY", "TLT"]].isna().any():
        continue
    r3 = me.iloc[i][["SPY", "TLT"]] / me.iloc[i-3][["SPY", "TLT"]] - 1
    win = r3.idxmax()
    tw_rows[me.index[i+1]] = {"SPY": 1.0 if win == "SPY" else 0.0,
                              "TLT": 1.0 if win == "TLT" else 0.0}
tw = pd.DataFrame(tw_rows).T
monthly_report("r8-spy-tlt-relmom-3m", tw, ["SPY", "TLT"])

# ---------- invvol base + trend ----------
def invvol_weights():
    tw_rows = {}
    assets4 = ["SPY", "TLT", "GLD", "EFA"]
    for i in range(len(me) - 1):
        s_date = me.index[i]
        win = dret[dret.index <= s_date].tail(63)
        if len(win) < 63 or win[assets4].isna().any().any():
            continue
        vol = win[assets4].std(ddof=1) * np.sqrt(252)
        if (vol <= 0).any():
            continue
        inv = 1.0 / vol
        w = inv / inv.sum()
        tw_rows[me.index[i+1]] = {a: float(w[a]) for a in assets4}
    return pd.DataFrame(tw_rows).T

def spy_trend(signal_pos):
    """+1 if SPY month-end close > 10m SMA incl signal month, else -1."""
    s = me.iloc[signal_pos]["SPY"]
    sma = me.iloc[signal_pos-9:signal_pos+1]["SPY"].mean()
    return 1 if s > sma else -1

base_inv = invvol_weights()
# map holding month -> signal pos
pos_of = {dt: i for i, dt in enumerate(me.index)}
tilt_rows = {}
for hdate, w in base_inv.iterrows():
    si = pos_of[hdate] - 1
    if si < 9:
        continue
    t = spy_trend(si)
    wspy = float(np.clip(w["SPY"] + 0.25 * t, 0, 1))
    rest = 1.0 - wspy
    base_rest = 1.0 - float(w["SPY"])
    nw = {"SPY": wspy}
    for a in ["TLT", "GLD", "EFA"]:
        nw[a] = float(w[a]) / base_rest * rest if base_rest > 0 else rest / 3.0
    tilt_rows[hdate] = nw
monthly_report("r8-invvol-tilt", pd.DataFrame(tilt_rows).T, ["SPY", "TLT", "GLD", "EFA"])

# ---------- 5. permanent + tilt ----------
tw_rows = {}
for i in range(len(me) - 1):
    if i < 9:
        continue
    t = spy_trend(i)
    wspy = float(np.clip(0.25 + 0.25 * t, 0, 1))
    rest = (1.0 - wspy) / 3.0
    tw_rows[me.index[i+1]] = {"SPY": wspy, "TLT": rest, "GLD": rest, "SHY": rest}
monthly_report("r8-perm-tilt", pd.DataFrame(tw_rows).T, ["SPY", "TLT", "GLD", "SHY"])

with open(BASE + "/results.json", "w") as f:
    json.dump(results, f, indent=1, ensure_ascii=False)
print("\nDONE")
