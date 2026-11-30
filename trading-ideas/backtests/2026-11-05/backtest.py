"""2026-11-05 round backtests: HFEA, Halloween, sector weekly reversal, BAB (SPLV/SPHB).
Pre-registered in PRE_REGISTER.md. FX carry is separate (backtest_carry.py, needs FRED).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import *

R = {}

# ---------- shared SPY ----------
spy_px = load_daily("SPY")
spy_daily_ret = spy_px.pct_change()

def spy_monthly(start, end):
    s = spy_daily_ret.loc[start:end]
    return monthly_returns(s)

def spy_weekly(start, end):
    s = spy_daily_ret.loc[start:end]
    return weekly_returns(s)

# ============================================================
# 01 r10-hfea-quarterly
# ============================================================
def test_hfea():
    up = load_daily("UPRO"); tm = load_daily("TMF")
    idx = up.index.intersection(tm.index)
    up, tm = up.loc[idx], tm.loc[idx]
    r_up, r_tm = up.pct_change(), tm.pct_change()
    start = pd.Timestamp("2009-06-30"); end = pd.Timestamp("2026-10-31")
    days = idx[(idx > start) & (idx <= end)]
    w_up, w_tm = 0.55, 0.45
    legs = 2  # initial allocation: buy UPRO + buy TMF
    rets = {}
    prev_month_end = None
    for d in days:
        r = w_up * r_up.loc[d] + w_tm * r_tm.loc[d]
        # quarter-end rebalance at close
        if d.is_quarter_end:
            turn = abs(0.55 - w_up) + abs(0.45 - w_tm)
            if abs(0.55 - w_up) > 1e-4:
                legs += 2
            r -= turn * COST
            w_up, w_tm = 0.55, 0.45
        else:
            # drift weights by today's returns
            g_up = w_up * (1 + r_up.loc[d]); g_tm = w_tm * (1 + r_tm.loc[d])
            tot = g_up + g_tm
            w_up, w_tm = g_up / tot, g_tm / tot
        rets[d] = r
    daily = pd.Series(rets)
    # initial cost (full notional) deducted from first day
    daily.iloc[0] -= 1.0 * COST
    monthly = monthly_returns(daily)
    spy_m = spy_monthly("2009-07-01", "2026-10-31")
    spy_d = spy_daily_ret.loc["2009-07-01":"2026-10-31"]
    rep = report("r10-hfea-quarterly", daily, monthly, 12, spy_px.loc["2009-07-01":"2026-10-31"],
                 spy_m, legs, "2009-07-01→2026-10-31")
    rep["detail"] = {"rebalances": int(sum(1 for d in days if d.is_quarter_end)),
                     "screen_range": [str(monthly.index[0].date()), str(monthly.index[int(len(monthly)*0.8)-1].date())],
                     "holdout_range": [str(monthly.index[int(len(monthly)*0.8)].date()), str(monthly.index[-1].date())]}
    return rep

# ============================================================
# 02 r10-halloween
# ============================================================
def test_halloween():
    dtb3 = pd.read_csv("fred_DTB3.csv", index_col=0, parse_dates=True)["DTB3"]
    dtb3 = dtb3.replace(".", np.nan).astype(float) / 100.0  # annual yield fraction
    spy = spy_px
    days = spy.index[(spy.index >= "1993-11-01") & (spy.index <= "2026-10-31")]
    cash_yield = dtb3.reindex(days).ffill()  # yield as of last observation
    spy_r = spy_px.pct_change()
    rets, legs, switches = {}, 0, 0
    prev_season = None
    for d in days:
        season_spy = d.month in (11, 12, 1, 2, 3, 4)
        if prev_season is None:
            legs += 1  # initial buy SPY (Nov 1993)
            r = spy_r.loc[d] - COST  # initial cost on first day
        elif season_spy != prev_season:
            switches += 1
            legs += 2
            r = (spy_r.loc[d] if season_spy else cash_yield.loc[d] / 360.0) - COST
        else:
            r = spy_r.loc[d] if season_spy else cash_yield.loc[d] / 360.0
        rets[d] = r
        prev_season = season_spy
    daily = pd.Series(rets)
    monthly = monthly_returns(daily)
    spy_m = spy_monthly("1993-11-01", "2026-10-31")
    rep = report("r10-halloween", daily, monthly, 12, spy_px.loc["1993-11-01":"2026-10-31"],
                 spy_m, legs, "1993-11-01→2026-10-31")
    rep["detail"] = {"switches": int(switches)}
    return rep

# ============================================================
# 04 r10-sector-strev-1w
# ============================================================
SECTORS = ["XLB","XLE","XLF","XLI","XLK","XLP","XLU","XLV","XLY"]
def test_sector_strev():
    px = {t: load_daily(t) for t in SECTORS}
    P = pd.DataFrame(px).sort_index()
    # Friday closes
    fri = P.resample("W-FRI").last()
    fri = fri.loc["1999-01-01":"2026-10-30"]
    prior_ret = fri.pct_change()  # Friday-to-Friday return ending this Friday
    # signal at Friday t uses prior_ret[t]; holdings for week t -> t+1
    daily = P.pct_change()
    rets_daily = {}
    legs = 0
    prev_long, prev_short = set(), set()
    # iterate over Fridays; holding week = (fri t, fri t+1]
    fridays = fri.index
    for i in range(1, len(fridays) - 1):
        f0, f1 = fridays[i], fridays[i+1]
        sig = prior_ret.loc[f0].dropna()
        if len(sig) < 9:
            continue
        ranked = sig.sort_values()
        long_set = set(ranked.index[:3]); short_set = set(ranked.index[-3:])
        # legs: each name in the symmetric difference = 1 trade (a close or an open)
        changed = len(long_set.symmetric_difference(prev_long)) + len(short_set.symmetric_difference(prev_short))
        legs += changed
        # daily returns over the holding week (days after f0 up to and incl f1)
        week_days = daily.index[(daily.index > f0) & (daily.index <= f1)]
        n_long, n_short = len(long_set), len(short_set)
        for d in week_days:
            r = daily.loc[d, list(long_set)].mean() - daily.loc[d, list(short_set)].mean()
            if d == f1:
                # rebalance cost at Friday close: each changed name trades 1/3 of one side's notional
                r -= changed * (1.0/3.0) * COST
            rets_daily[d] = r
        prev_long, prev_short = long_set, short_set
    daily_s = pd.Series(rets_daily).sort_index()
    weekly = weekly_returns(daily_s)
    spy_w = spy_weekly(daily_s.index[0], daily_s.index[-1])
    # align weekly series
    common = weekly.index.intersection(spy_w.index)
    weekly, spy_w = weekly.loc[common], spy_w.loc[common]
    rep = report("r10-sector-strev-1w", daily_s, weekly, 52, spy_px.loc[daily_s.index[0]:daily_s.index[-1]],
                 spy_w, legs, f"{daily_s.index[0].date()}→{daily_s.index[-1].date()}")
    rep["detail"] = {"n_weeks": int(len(weekly))}
    return rep

# ============================================================
# 05 r10-bab-splv-sphb
# ============================================================
def test_bab():
    splv = load_daily("SPLV"); sphb = load_daily("SPHB")
    idx = splv.index.intersection(sphb.index)
    rl, rh, rs = splv.pct_change(), sphb.pct_change(), spy_daily_ret
    months = pd.period_range("2011-09", "2026-10", freq="M")
    # month-end dates present in data
    me_dates = {}
    for p in months:
        m_idx = idx[(idx.year == p.year) & (idx.month == p.month)]
        if len(m_idx):
            me_dates[p] = m_idx[-1]
    wL = wS = 0.0
    legs = 0
    rets_daily = {}
    beta_log = []
    for j, p in enumerate(months):
        if p not in me_dates:
            continue
        me = me_dates[p]
        # beta on trailing up-to-252 trading days ending at month-end, need >=63 obs
        # (dropna-aligned: the first pct_change row is NaN and must not poison np.cov)
        hist = idx[(idx <= me)][-252:]
        dfb = pd.DataFrame({"l": rl.reindex(hist), "h": rh.reindex(hist),
                            "s": rs.reindex(hist)}).dropna()
        if len(dfb) < 63:
            continue
        bl = np.cov(dfb["l"], dfb["s"])[0,1] / np.var(dfb["s"])
        bs = np.cov(dfb["h"], dfb["s"])[0,1] / np.var(dfb["s"])
        bl = float(np.clip(bl, 0.1, 5.0)); bs = float(np.clip(bs, 0.1, 5.0))
        nL, nS = 1.0/bl, 1.0/bs
        # only trade if a holding month follows (skip the final month-end: no holding period after window end)
        if j + 1 >= len(months) or months[j+1] not in me_dates:
            break
        # trade at month-end close: cost + legs on turnover vs current weights
        turn = abs(nL - wL) + abs(nS - wS)
        if wL == 0.0:
            legs += 2  # initial: buy SPLV + short SPHB
        else:
            if abs(nL - wL) > 1e-3: legs += 1
            if abs(nS - wS) > 1e-3: legs += 1
        beta_log.append((str(me.date()), round(bl,3), round(bs,3), round(nL,3), round(nS,3)))
        # holding days: next month's trading days
        p2 = months[j+1]
        hold_days = idx[(idx > me) & (idx <= me_dates[p2])]
        for k, d in enumerate(hold_days):
            r = nL * rl.loc[d] - nS * rh.loc[d]
            if k == 0:
                r -= turn * COST  # rebalance cost charged first holding day
            rets_daily[d] = r
        wL, wS = nL, nS
    daily_s = pd.Series(rets_daily).sort_index()
    monthly = monthly_returns(daily_s)
    spy_m = spy_monthly(daily_s.index[0], daily_s.index[-1])
    common = monthly.index.intersection(spy_m.index)
    monthly, spy_m = monthly.loc[common], spy_m.loc[common]
    rep = report("r10-bab-splv-sphb", daily_s, monthly, 12, spy_px.loc[daily_s.index[0]:daily_s.index[-1]],
                 spy_m, legs, f"{daily_s.index[0].date()}→{daily_s.index[-1].date()}")
    rep["detail"] = {"beta_log_first3": beta_log[:3], "beta_log_last3": beta_log[-3:]}
    # robustness: dollar-neutral 100/100
    # recompute dollar-neutral: monthly returns of SPLV - SPHB, cost only initial
    mL = monthly_returns(rl.loc[daily_s.index[0]:daily_s.index[-1]])
    mS = monthly_returns(rh.loc[daily_s.index[0]:daily_s.index[-1]])
    dn_m = (mL - mS)
    dn_m.iloc[0] -= 2 * COST
    rep["robustness_dollar_neutral"] = {
        "full_sharpe": sharpe(dn_m, 12),
        "screen_sharpe": sharpe(split80(dn_m)[0], 12),
        "holdout_sharpe": sharpe(split80(dn_m)[1], 12),
        "cum": cumret(dn_m)}
    return rep

if __name__ == "__main__":
    which = sys.argv[1:] or ["hfea", "halloween", "sector", "bab"]
    for w in which:
        fn = {"hfea": test_hfea, "halloween": test_halloween,
              "sector": test_sector_strev, "bab": test_bab}[w]
        rep = fn()
        R[rep["id"]] = rep
        print("=" * 70)
        print(json.dumps(rep, indent=1, default=str))
    json.dump(R, open("results.json", "w"), indent=1, default=str)
    print("saved results.json")
