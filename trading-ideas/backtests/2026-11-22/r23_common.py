"""r23 shared helpers (2026-11-19 round). Imports lib only.
- load_adj(t): Adj Close series.
- spy_ohlc_adj(): SPY OHLC scaled to adjusted basis (factor = Adj Close / Close).
- month_ends(CAL): last trading day of each month.
- build_monthly_switch(signals, ...): monthly two-state / multi-holding switch.
  signals: list of (signal_date, weights dict ticker->weight) ordered by signal
  month-end. Execution: first trading day of next month, at that day's close
  (monthly convention, PRE_REGISTER §2); the holding earns returns from the
  day AFTER the exec day through the next exec day (same convention as r22
  inflation-compass: days (exec_day, next_exec_day]). Cost = turnover*5bps
  deducted on the exec day. Returns (strat_daily, legs, switches).
- build_static_portfolio(tickers, weights, start, end): fixed-weight portfolio
  with annual Dec month-end rebalance back to target weights; weights drift
  daily by returns; cost = turnover*5bps deducted on the first trading day
  after each Dec rebalance. Returns (strat_daily, legs_months).
"""
import pandas as pd, numpy as np, sys
sys.path.insert(0, ".")
from lib import monthly_returns

CAL = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True).index

def load_adj(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

def spy_ohlc_adj():
    d = pd.read_csv("SPY_ohlc.csv", index_col=0, parse_dates=True)
    f = d["Adj Close"] / d["Close"]
    return pd.DataFrame({
        "open": d["Open"] * f, "high": d["High"] * f,
        "low": d["Low"] * f, "close": d["Adj Close"]}, index=d.index)

def month_ends(cal=CAL):
    me = pd.Series(cal).groupby(cal.to_period("M")).max()
    return pd.DatetimeIndex(me.values)

def build_monthly_switch(signals, cal=CAL):
    """signals: [(signal_date, {ticker: weight})]; holding applies to the
    calendar month after signal_date. Returns strat_daily, legs, switches."""
    px = {}
    ret = {}
    def R(t):
        if t not in ret:
            p = load_adj(t).reindex(cal)
            px[t] = p
            ret[t] = p.pct_change(fill_method=None)
        return ret[t]
    strat_daily = pd.Series(index=cal, dtype=float)
    cost_day = {}
    prev_w = None
    legs = 0
    switches = 0
    for k, (sig_date, w) in enumerate(signals):
        nxt_month = sig_date + pd.offsets.MonthBegin(1)
        exec_day = cal[cal >= nxt_month][0]
        legs += 1
        if prev_w is not None and w != prev_w:
            switches += 1
        keys = set(w) | set(prev_w or {})
        turnover = sum(abs(w.get(t, 0.0) - (prev_w or {}).get(t, 0.0)) for t in keys)
        if turnover > 0:
            cost_day[exec_day] = turnover * 0.0005
        if k + 1 < len(signals):
            nxt_month2 = signals[k + 1][0] + pd.offsets.MonthBegin(1)
            nxt_exec = cal[cal >= nxt_month2][0]
        else:
            nxt_exec = cal[-1] + pd.Timedelta(days=1)
        days = cal[(cal > exec_day) & (cal <= nxt_exec)]
        r = None
        for t, wt in w.items():
            rt = R(t).loc[days] * wt
            r = rt if r is None else r + rt
        strat_daily.loc[days] = r
        prev_w = w
    strat_daily = strat_daily.dropna()
    for d, c in cost_day.items():
        if d in strat_daily.index:
            strat_daily.loc[d] -= c
    return strat_daily, legs, switches

def build_static_portfolio(tickers, weights, start, end, cal=CAL):
    """Fixed target weights, annual rebalance at Dec month-end close.
    strat_daily covers [start, end]; legs = months * n_tickers."""
    px = {t: load_adj(t).reindex(cal) for t in tickers}
    ret = {t: px[t].pct_change(fill_method=None) for t in tickers}
    me = month_ends(cal)
    dec_mes = [d for d in me if d.month == 12 and d >= pd.Timestamp(start)
               and d < pd.Timestamp(end)]
    # rebalance dates: Dec month-ends; weights reset effective next trading day
    w = np.array(weights, dtype=float)
    strat_daily = pd.Series(index=cal, dtype=float)
    cost_day = {}
    days = cal[(cal >= pd.Timestamp(start)) & (cal <= pd.Timestamp(end))]
    for i, d in enumerate(days):
        if i == 0:
            continue
        prev = days[i - 1]
        # if prev day was a Dec month-end, reset weights (cost on today)
        if prev in dec_mes:
            # grown weights at prev close
            grown = w * np.array([1 + (ret[t].loc[prev] if pd.notna(ret[t].loc[prev]) else 0.0)
                                  for t in tickers])
            grown = grown / grown.sum()
            turnover = float(np.abs(grown - np.array(weights)).sum())
            if turnover > 0:
                cost_day[d] = turnover * 0.0005
            w = np.array(weights, dtype=float)
        r = 0.0
        for j, t in enumerate(tickers):
            r += w[j] * (ret[t].loc[d] if pd.notna(ret[t].loc[d]) else 0.0)
        # drift weights by today's returns
        rr = np.array([ret[t].loc[d] if pd.notna(ret[t].loc[d]) else 0.0 for t in tickers])
        w = w * (1 + rr)
        w = w / w.sum()
        strat_daily.loc[d] = r
    strat_daily = strat_daily.dropna()
    for d, c in cost_day.items():
        if d in strat_daily.index:
            strat_daily.loc[d] -= c
    n_months = len(pd.period_range(pd.Timestamp(start).to_period("M"),
                                   pd.Timestamp(end).to_period("M"), freq="M"))
    return strat_daily, n_months * len(tickers), len(dec_mes)
