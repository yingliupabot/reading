"""r13-52wh-gh: George & Hwang (2004) 52-week-high nearness cross-section.
Monthly formation, 1-month skip, 6-month overlapping holding (JT-style).
Universe: 2026-11-08 S&P 500 constituents (survivorship bias disclosed).
Daily strategy returns built from monthly weights x daily stock returns,
so the bear segment uses true daily returns (same convention as r11-commod).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
import lib

close = pd.read_pickle('panel_close.pkl')
panel_all = pd.read_pickle('panel_close.pkl')
# FIX: panel calendar is the union incl. BTC weekend rows (all-NaN for stocks).
# Restrict to SPY trading days so month-ends are true last trading days.
spy_px = panel_all['SPY'].dropna()
close = close.loc[spy_px.index]
sp500 = [t for t in open('../2026-11-08-daily-digging/sp500_tickers.txt').read().split()
         if t in close.columns and t != 'SPY']
close = close[sp500]
spy_ret_d = spy_px.pct_change()

month_ends = close.groupby(close.index.to_period('M')).tail(1).index
month_ends = pd.DatetimeIndex(sorted(month_ends))
month_ends = month_ends[month_ends <= '2026-10-31']  # pre-registered window end; panel runs to 11-07
mclose = close.loc[month_ends]
nearness = (close / close.rolling(252, min_periods=252).max()).loc[month_ends]
dret = close.pct_change()

# --- form cohorts at month-end index i; hold months i+2..i+7 ---
cohorts = {}
for i, T in enumerate(month_ends):
    s = nearness.iloc[i].dropna()
    if len(s) < 100:
        continue
    s_sorted = s.sort_values(ascending=False, kind='mergesort')
    n = len(s_sorted)
    k = max(1, int(round(n * 0.10)))
    cohorts[i] = (list(s_sorted.index[:k]), list(s_sorted.index[-k:]))
print('cohorts formed:', len(cohorts), 'first', month_ends[list(cohorts)[0]].date(),
      'last', month_ends[list(cohorts)[-1]].date(), flush=True)

# --- monthly weights W[h] (signed, long +1 / short -1, NAV=long notional) ---
W = {}
legs_total = 0
for h in range(2, len(month_ends)):
    live = [cohorts[i] for i in range(h - 7, h - 1) if i in cohorts]
    if not live:
        continue
    w = pd.Series(0.0, index=close.columns)
    for (lg, sh) in live:
        w.loc[lg] += (1.0 / len(live)) / len(lg)
        w.loc[sh] -= (1.0 / len(live)) / len(sh)
    W[h] = w
    if (h - 2) in cohorts:
        lg, sh = cohorts[h - 2]
        legs_total += len(lg) + len(sh)
    if (h - 8) in cohorts:
        lg, sh = cohorts[h - 8]
        legs_total += len(lg) + len(sh)

# --- daily strategy returns: W[h] x daily stock returns, cost on 1st trading day ---
daily = {}
prev_w = pd.Series(0.0, index=close.columns)
for h in sorted(W):
    w = W[h]
    turn = 0.5 * float(np.abs(w.values - prev_w.values).sum())
    cost = lib.COST * turn
    # trading days in holding month h: (month_ends[h-1], month_ends[h]]
    start = month_ends[h - 1]
    end = month_ends[h]
    days = dret.index[(dret.index > start) & (dret.index <= end)]
    for j, d in enumerate(days):
        r = float(np.nansum(w.values * dret.loc[d].values))
        if j == 0:
            r -= cost
        daily[d] = r
    prev_w = w
strat_daily = pd.Series(daily).sort_index()
strat_monthly = (1 + strat_daily).resample('M').prod() - 1
spy_m = lib.monthly_returns(spy_ret_d.loc[strat_daily.index[0]:strat_daily.index[-1]])
common = strat_monthly.index.intersection(spy_m.index)
strat_monthly, spy_m = strat_monthly.loc[common], spy_m.loc[common]
print('hold months:', len(strat_monthly), strat_monthly.index[0].date(), '->',
      strat_monthly.index[-1].date())
print('legs total:', legs_total)

rep = lib.report('r13-52wh-gh', strat_daily, strat_monthly, 12, spy_px, spy_m,
                 legs_total, '2007-03->2026-10 monthly')
print(json.dumps(rep, indent=1, default=str))
json.dump(rep, open('results_52wh.json', 'w'), indent=1, default=str)
