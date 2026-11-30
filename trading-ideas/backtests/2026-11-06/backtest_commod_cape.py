"""2026-11-06 round backtest: r11-commod-mom + r11-cape-alloc.
Pre-registered in PRE_REGISTER.md section 2-03/04.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import *

spy_px = load_daily("SPY")
spy_daily_ret = spy_px.pct_change()
shy_px = load_daily("SHY")
shy_daily_ret = shy_px.pct_change()

# ---------- 03 commodity momentum top2, 12-1m, monthly ----------
tickers = ["GLD", "USO", "DBA", "DBB"]
px = {t: load_daily(t) for t in tickers}
mret_px = {}
for t in tickers:
    m = px[t].resample("M").last()
    mret_px[t] = m.pct_change()
months = pd.period_range("2008-02", "2026-10", freq="M")
monthly_rets, daily_rets, legs = [], {}, 0
prev = set()
for m in months:
    form = {}
    for t in tickers:
        w = pd.period_range(m - 13, m - 2, freq="M")
        w_ts = pd.DatetimeIndex([p.to_timestamp() + pd.offsets.MonthEnd(0) for p in w])
        s = mret_px[t].reindex(w_ts)
        if s.isna().any():
            continue
        form[t] = float((1 + s).prod() - 1)
    if len(form) < 4:
        continue
    ranked = sorted(form.items(), key=lambda kv: kv[1])
    hold = set([t for t, _ in ranked[-2:]])
    ch = len(hold.symmetric_difference(prev))
    legs += ch * 1  # each changed holding = 1 leg (sell old + buy new counted via sym diff)
    # monthly return: equal weight top2, using month m total returns
    r_m = 0.0
    for t in hold:
        r_m += mret_px[t].loc[m.to_timestamp() + pd.offsets.MonthEnd(0)] / 2.0
    r_m -= ch * 0.5 * COST  # each changed leg trades 1/2 of portfolio
    monthly_rets.append((m.to_timestamp() + pd.offsets.MonthEnd(0), r_m))
    # daily returns within month: equal-weight top2 daily Adj Close returns
    d0, d1 = m.to_timestamp(), m.end_time
    days = sorted(set().union(*[set(px[t].loc[d0:d1].index) for t in hold]))
    for d in days:
        r_d = 0.0
        for t in hold:
            srs = px[t]
            if d not in srs.index:
                continue
            pos = srs.index.get_loc(d)
            if pos == 0:
                continue
            r_d += (srs.loc[d] / srs.loc[srs.index[pos - 1]] - 1) / 2.0
        if d == days[0]:
            r_d -= ch * 0.5 * COST
        daily_rets[d] = r_d
    prev = hold
mret = pd.Series({d: v for d, v in monthly_rets}).sort_index()
dret = pd.Series(daily_rets).sort_index()
spy_m = monthly_returns(spy_daily_ret.loc[mret.index[0]:mret.index[-1]])
common = mret.index.intersection(spy_m.index)
mret, spy_m = mret.loc[common], spy_m.loc[common]
rep_commod = report("r11-commod-mom", dret, mret, 12, spy_px.loc[mret.index[0]:mret.index[-1]],
                    spy_m, legs, f"{mret.index[0].date()}→{mret.index[-1].date()}")
rep_commod["detail"] = {"n_months": int(len(mret))}
print("r11-commod-mom months:", len(mret), "legs:", legs)

# ---------- 04 CAPE allocation ----------
cape = pd.read_csv("cape_monthly.csv", index_col=0, parse_dates=True)["cape"]
cape = cape[cape.index.day == 1]  # 1st-of-month values only (drop Nov 5, 2026 mid-month update)
cape.index = cape.index.to_period("M")
months = pd.period_range("2006-01", "2026-10", freq="M")
monthly_rets, daily_rets, legs = [], {}, 0
prev_w = None
for m in months:
    pm = m - 1
    c = cape.get(pm, np.nan)
    if pd.isna(c):
        continue
    w = float(np.clip((35.0 - c) / 20.0, 0.0, 1.0))
    # hold w in SPY, 1-w in SHY during month m
    spy_m_ret = monthly_returns(spy_daily_ret.loc[m.to_timestamp():m.end_time])
    shy_m_ret = monthly_returns(shy_daily_ret.loc[m.to_timestamp():m.end_time])
    r_m = w * float(spy_m_ret.iloc[0]) + (1 - w) * float(shy_m_ret.iloc[0])
    ch = 0
    if prev_w is None:
        legs += 2  # initial build: SPY + SHY
    elif abs(w - prev_w) > 1e-9:
        legs += 2  # monthly rebalance trades both legs
        ch = 2
    r_m -= ch * COST * max(w, 1 - w) * 0  # placeholder, replaced below
    # cost: traded notional = |w - prev_w| of portfolio, one-way 5bps, both sides
    if prev_w is not None:
        r_m -= abs(w - prev_w) * COST
    monthly_rets.append((m.to_timestamp() + pd.offsets.MonthEnd(0), r_m))
    d0, d1 = m.to_timestamp(), m.end_time
    sd = spy_daily_ret.loc[d0:d1]
    hd = shy_daily_ret.loc[d0:d1]
    days = sd.index.union(hd.index)
    for d in days:
        rs = sd.get(d, 0.0)
        rh = hd.get(d, 0.0)
        r_d = w * (rs if pd.notna(rs) else 0.0) + (1 - w) * (rh if pd.notna(rh) else 0.0)
        if d == days[0] and prev_w is not None:
            r_d -= abs(w - prev_w) * COST
        daily_rets[d] = r_d
    prev_w = w
mret = pd.Series({d: v for d, v in monthly_rets}).sort_index()
dret = pd.Series(daily_rets).sort_index()
spy_m = monthly_returns(spy_daily_ret.loc[mret.index[0]:mret.index[-1]])
common = mret.index.intersection(spy_m.index)
mret, spy_m = mret.loc[common], spy_m.loc[common]
rep_cape = report("r11-cape-alloc", dret, mret, 12, spy_px.loc[mret.index[0]:mret.index[-1]],
                  spy_m, legs, f"{mret.index[0].date()}→{mret.index[-1].date()}")
rep_cape["detail"] = {"n_months": int(len(mret)), "cape_start": float(cape.get(pd.Period("2005-12", "M"))),
                      "cape_end": float(cape.get(pd.Period("2026-09", "M")))}
print("r11-cape-alloc months:", len(mret), "legs:", legs)

out = {"r11-commod-mom": rep_commod, "r11-cape-alloc": rep_cape}
json.dump(out, open("results_commod_cape.json", "w"), indent=1, default=str)
print(json.dumps(out, indent=1, default=str))
