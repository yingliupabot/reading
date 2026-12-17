"""Batch2 2026-12-17: B1 FinLab rotation, B4 alpha rotation, B3 USO expiry, B5 lower-high/low.
Gate v2026-12-09 n_eff=450. Cash=max(0,1-longs)."""
import os, numpy as np, pandas as pd, yfinance as yf
from common_bt import load_panel, strat_daily, to_monthly, bear_mask_monthly, bear_mask_daily, run_gate, add_bear, summarize, write_results, WORK
import factors

TICKERS = "SPY QQQ QLD SSO IEF GLD SHY USO XLB XLE XLF XLI XLK XLP XLU XLV XLY".split()
panel = load_panel(TICKERS, start="2005-01-01", end="2026-12-17")
P = panel[panel["SPY"].notna()].sort_index()
spy_m_all = to_monthly(P["SPY"].pct_change()); spy_d = P["SPY"].pct_change()
me_dates = P.groupby(P.index.to_period("M")).tail(1).index
mc = P.loc[me_dates].copy(); mc.index = mc.index.to_period("M")

def finish(w):
    w = w.copy(); longs = w.drop(columns=["CASH"]).clip(lower=0).sum(axis=1)
    w["CASH"] = (1 - longs).clip(lower=0); return w

def run_monthly(name, w_period, meta):
    w = w_period.copy()
    pos = {p: i for i, p in enumerate(mc.index)}
    w.index = [me_dates[pos[p]] for p in w.index]; w = finish(w)
    res = {bps: strat_daily(P, w, cost_bps=bps) for bps in (5, 10, 20)}
    turn, legs = res[5][1], res[5][2]
    by = {bps: to_monthly(res[bps][0]) for bps in res}
    first = w_period.index[0] + 1
    idx = pd.PeriodIndex([p for p in by[5].index if first <= p <= pd.Period("2026-11", "M")])
    strat, spy = by[5].loc[idx], spy_m_all.loc[idx]
    by = {bps: by[bps].loc[idx] for bps in by}
    bear = bear_mask_monthly(P["SPY"], idx); yrs = len(idx) / 12
    out = run_gate(strat, spy, freq="M", turnover_per_year=turn / yrs, strat_by_cost=by, bear=bear)
    out = add_bear(out, strat, spy, bear)
    out.update(legs=int(legs), turnover_per_year=turn / yrs, cost_drag_bps_per_year=turn / yrs * 5,
               cash_convention="CASH=max(0,1-long_exposure); short rebate=0")
    print("==", name, len(idx), idx[0], idx[-1], "legs", legs); summarize(out)
    write_results("results_%s.json" % name, out, meta); return out

def run_daily(name, W_hold, meta, start):
    """W_hold: DataFrame indexed by holding day (weight during that day)."""
    W = finish(W_hold.loc[start:"2026-12-16"].copy())
    # decision weights: decision at prior trading day close -> strat_daily applies next day
    idx_all = P.index
    dec_dates, dec_rows = [], []
    for d in W.index:
        i = idx_all.get_loc(d)
        if i == 0: continue
        dec_dates.append(idx_all[i - 1]); dec_rows.append(W.loc[d].values)
    w = pd.DataFrame(dec_rows, index=pd.DatetimeIndex(dec_dates), columns=W.columns)
    w = w[~w.index.duplicated(keep="last")]
    res = {bps: strat_daily(P, w, cost_bps=bps) for bps in (5, 10, 20)}
    s, turn, legs = res[5]
    s = s.loc[start:"2026-12-16"]; spy = spy_d.loc[s.index]
    by = {bps: res[bps][0].loc[s.index] for bps in res}
    bear = bear_mask_daily(P["SPY"], s.index); yrs = len(s) / 252
    out = run_gate(s, spy, freq="D", turnover_per_year=turn / yrs, strat_by_cost=by, bear=bear)
    out = add_bear(out, s, spy, bear)
    out.update(legs=int(legs), turnover_per_year=turn / yrs, cost_drag_bps_per_year=turn / yrs * 5,
               cash_convention="CASH=max(0,1-long_exposure); short rebate=0")
    print("==", name, len(s), s.index[0].date(), s.index[-1].date(), "legs", legs); summarize(out)
    write_results("results_%s.json" % name, out, meta); return out

# OHLC for SPY + B1 tickers (lows)
ohlc = {}
for t in ["SPY", "QLD", "SSO", "IEF", "GLD", "SHY"]:
    df = yf.download(t, start="2005-01-01", end="2026-12-17", auto_adjust=False, progress=False)
    if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
    ohlc[t] = df
    print(t, "ohlc", len(df), df.index[0].date(), df.index[-1].date())

# ---- B1 FinLab rotation with daily 6% stop ----
qqq = P["QQQ"]; sma200 = qqq.rolling(200).mean(); ret126 = qqq / qqq.shift(126) - 1
defe = ["IEF", "GLD", "SHY"]
score = {t: (P[t] / P[t].shift(63) - 1) - (P[t] / P[t].shift(21) - 1) for t in defe}
cols1 = ["QLD", "SSO"] + defe
W = pd.DataFrame(0.0, index=P.index, columns=cols1 + ["CASH"])
me_set = list(me_dates)
for i, d in enumerate(me_set[:-1]):
    if d < pd.Timestamp("2006-12-01") or pd.isna(sma200.loc[d]) or pd.isna(ret126.loc[d]): continue
    nxt = me_set[i + 1]
    days = P.index[(P.index > d) & (P.index <= nxt)]
    if qqq.loc[d] > sma200.loc[d] and ret126.loc[d] > 0:
        holdings = {"QLD": 0.5, "SSO": 0.5}
    else:
        best = max(defe, key=lambda t: score[t].loc[d] if pd.notna(score[t].loc[d]) else -9)
        holdings = {best: 1.0}
    stopped = set()
    for day in days:
        for t, wt in holdings.items():
            if t in stopped: continue
            W.loc[day, t] = wt
            low = ohlc[t]["Low"].reindex([day]).iloc[0]
            if pd.notna(low) and low <= P.loc[d, t] * 0.94:
                stopped.add(t)  # exit at that day close; cash after
# monthly aggregation of daily strat: use run_daily machinery then convert? Gate freq M per pre-reg:
# build decision weights daily and aggregate returns to monthly
W1 = finish(W.loc["2007-01-01":"2026-11-30"].copy())
dec_dates, dec_rows = [], []
for d in W1.index:
    i = P.index.get_loc(d)
    dec_dates.append(P.index[i - 1]); dec_rows.append(W1.loc[d].values)
w1 = pd.DataFrame(dec_rows, index=pd.DatetimeIndex(dec_dates), columns=W1.columns)
res = {bps: strat_daily(P, w1, cost_bps=bps) for bps in (5, 10, 20)}
by = {bps: to_monthly(res[bps][0]) for bps in res}
idx = pd.PeriodIndex([p for p in by[5].index if pd.Period("2007-01", "M") <= p <= pd.Period("2026-11", "M")])
strat, spy = by[5].loc[idx], spy_m_all.loc[idx]
by = {bps: by[bps].loc[idx] for bps in by}
bear = bear_mask_monthly(P["SPY"], idx); turn, legs = res[5][1], res[5][2]; yrs = len(idx) / 12
out = run_gate(strat, spy, freq="M", turnover_per_year=turn / yrs, strat_by_cost=by, bear=bear)
out = add_bear(out, strat, spy, bear)
out.update(legs=int(legs), turnover_per_year=turn / yrs, cost_drag_bps_per_year=turn / yrs * 5,
           cash_convention="CASH=max(0,1-long_exposure); short rebate=0")
print("== B1", len(idx), idx[0], idx[-1], "legs", legs); summarize(out)
write_results("results_B1.json", out, {"id": "B1-finlab-etf-rotation",
    "rule": "QQQ>200DMA & 126d ret>0 -> QLD/SSO 50/50 else IEF/GLD/SHY best 63-21d mom 100%; 6% stop daily low vs entry close, exit close, cash to month-end; monthly"})

# ---- B4 alpha rotation, FF3 lagged one month ----
sectors = "XLB XLE XLF XLI XLK XLP XLU XLV XLY".split()
loaded = factors.load_factors("D", cache_dir=WORK)
print("factors loaded", type(loaded))
# factors.load_factors returns dict-like; inspect via factors_for_periods on daily dates
dates_all = [d.date() for d in P.index]
fac, filled = factors.factors_for_periods(dates_all, loaded)
F = pd.DataFrame({k: fac[k] for k in ["Mkt-RF", "SMB", "HML", "RF"]}, index=P.index)
print("FF daily", F.shape, F.index[0].date(), F.index[-1].date(), "filled", filled)
dret = P[sectors].pct_change()
periods = [p for p in mc.index if pd.Period("2006-12", "M") <= p <= pd.Period("2026-10", "M")]
w4 = pd.DataFrame(0.0, index=pd.PeriodIndex(periods), columns=sectors + ["CASH"])
me_pos = {p: me_dates[i] for i, p in enumerate(mc.index)}
for p in periods:
    end_sig = me_pos[p - 1]  # factor lag: regression window ends prior month-end
    win = P.index[P.index <= end_sig][-252:]
    X = np.column_stack([np.ones(len(win)), F.loc[win, ["Mkt-RF", "SMB", "HML"]].values])
    alphas = {}
    for t in sectors:
        y = (dret.loc[win, t] - F.loc[win, "RF"]).values
        ok = np.isfinite(y) & np.isfinite(X).all(axis=1)
        beta, *_ = np.linalg.lstsq(X[ok], y[ok], rcond=None)
        alphas[t] = beta[0]
    top = sorted(alphas, key=alphas.get, reverse=True)[:3]
    for t in top: w4.loc[p, t] = 1 / 3
run_monthly("B4", w4, {"id": "B4-alpha-rotation",
    "rule": "9 SPDR sectors, 252d FF3 alpha (window ends prior month-end, factor-lag tradable) top3 equal weight monthly"})

# ---- B3 USO WTI expiry +1 buy close, +2 sell close ----
# CL expiry: 3rd business day before 25th of month prior to delivery month.
# Approx business days = SPY trading days.
tdays = P.index
expiries = []
for y in range(2006, 2027):
    for m in range(1, 13):
        # delivery month y-m; prior month 25th
        prior = pd.Timestamp(y, m, 1) - pd.Timedelta(days=1)
        d25 = pd.Timestamp(prior.year, prior.month, 25)
        before = tdays[tdays < d25]
        if len(before) >= 3:
            expiries.append(before[-3])
expiries = sorted(set(expiries))
W3 = pd.DataFrame(0.0, index=P.index, columns=["USO", "CASH"])
ntrades = 0
for e in expiries:
    i = tdays.get_loc(e)
    if i + 2 < len(tdays):
        hold_day = tdays[i + 2]  # buy close i+1, sell close i+2 -> earn i+2 return
        if hold_day >= pd.Timestamp("2006-05-01"):
            W3.loc[hold_day, "USO"] = 1.0; ntrades += 1
print("B3 expiries", len(expiries), "trades", ntrades, expiries[0], expiries[-1])
run_daily("B3", W3, {"id": "B3-uso-wti-expiry-rebound",
    "rule": "buy USO close expiry+1 trading day, sell close expiry+2; CL expiry=3rd trading day before 25th of prior month (approx)"},
    start="2006-05-01")

# ---- B5 lower high / lower low SPY 1-day ----
spy_ohlc = ohlc["SPY"].reindex(P.index)
sig = (spy_ohlc["High"] < spy_ohlc["High"].shift(1)) & (spy_ohlc["Low"] < spy_ohlc["Low"].shift(1))
W5 = pd.DataFrame(0.0, index=P.index, columns=["SPY", "CASH"])
hold_days = P.index[1:][sig.values[:-1]]
W5.loc[hold_days, "SPY"] = 1.0
print("B5 signals", int(sig.sum()))
run_daily("B5", W5, {"id": "B5-spy-lower-high-lower-low",
    "rule": "SPY High<prev High & Low<prev Low -> buy close, hold 1 day, sell close; N=1 of author N=1..10"},
    start="2006-01-01")
print("batch2 done")
