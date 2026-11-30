"""Independent recheck for r20-turnaround-tuesday (seed 20261116).
Does NOT import lib / backtest_turnaround_tuesday. Re-derives everything from the raw
CSV files with independent code: Wilder ATR(14) via explicit state loop, Monday
detection via calendar weekday, Sharpe/cum/maxDD via numpy. Compares 16 items.
"""
import pandas as pd, numpy as np, json, math

ohlc = pd.read_csv('SPY_ohlc.csv', index_col=0, parse_dates=True)
spy = pd.read_csv('SPY_daily.csv', index_col=0, parse_dates=True)['Adj Close']
bil = pd.read_csv('BIL_daily.csv', index_col=0, parse_dates=True)['Adj Close']
dates = list(ohlc.index)
O = ohlc['Open'].values; H = ohlc['High'].values; Lw = ohlc['Low'].values; C = ohlc['Close'].values

# --- ATR(14) Wilder, explicit state ---
tr = np.full(len(dates), np.nan)
for i in range(1, len(dates)):
    tr[i] = max(H[i] - Lw[i], abs(H[i] - C[i - 1]), abs(Lw[i] - C[i - 1]))
atr = np.full(len(dates), np.nan)
atr[14] = np.nanmean(tr[1:15])  # mean of first 14 TR values (indices 1..14)
for i in range(15, len(dates)):
    atr[i] = (atr[i - 1] * 13.0 + tr[i]) / 14.0

# --- Monday trades ---
spy_ret = spy.pct_change()
bil_ret = bil.pct_change().reindex(spy.index).fillna(0.0)
strat = bil_ret.copy()
legs = 0
stops = 0
pos_index = {d: k for k, d in enumerate(dates)}
for i, d in enumerate(dates):
    if d.weekday() != 0:
        continue
    if i == 0 or np.isnan(atr[i]):
        continue
    if not (C[i] < C[i - 1]):  # Monday close < prev trading day close
        continue
    if i + 1 >= len(dates):
        continue
    entry = C[i]
    stop = entry - 2.0 * atr[i]
    ex = dates[i + 1]
    exit_px = stop if Lw[i + 1] <= stop else C[i + 1]
    if Lw[i + 1] <= stop:
        stops += 1
    strat.loc[d] -= 0.0005
    strat.loc[ex] = (exit_px / entry - 1.0) - 0.0005
    legs += 1
strat = strat.loc['2006-01-03':'2026-11-13'].dropna()

# --- metrics, numpy only ---
def shp(s):
    s = np.asarray(s, dtype=float)
    s = s[~np.isnan(s)]
    return float(s.mean() / s.std(ddof=1) * math.sqrt(252))
def cum(s):
    v = np.asarray(s, dtype=float)
    v = v[~np.isnan(v)]
    return float(np.prod(1 + v) - 1)
def mdd(s):
    v = np.asarray(s, dtype=float)
    v = v[~np.isnan(v)]
    eq = np.cumprod(1 + v)
    return float((eq / np.maximum.accumulate(eq) - 1).min())

n = len(strat)
k = int(n * 0.8)
scr, hold = strat.iloc[:k], strat.iloc[k:]
bret = spy_ret.loc[strat.index]
# bear days: SPY drawdown >= 20% from running peak (Adj Close)
px = spy.loc[strat.index]
dd = px / px.cummax() - 1
bear_days = dd <= -0.20
s_bear = strat[bear_days]
b_bear = bret[bear_days]

mine = {
    'legs': legs, 'stops': stops, 'n': n,
    'screen_strat': shp(scr), 'screen_spy': shp(bret.iloc[:k]),
    'holdout_strat': shp(hold), 'holdout_spy': shp(bret.iloc[k:]),
    'bear_strat': shp(s_bear), 'bear_spy': shp(b_bear), 'bear_n': int(bear_days.sum()),
    'full_strat': shp(strat), 'full_spy': shp(bret),
    'cum_strat': cum(strat), 'cum_spy': cum(bret),
    'mdd_strat': mdd(strat), 'mdd_spy': mdd(bret),
}
ref = json.load(open('results_turnaround_tuesday.json'))
theirs = {
    'legs': ref['legs'], 'stops': ref['stopped_trades'], 'n': ref['n_native'],
    'screen_strat': ref['screen']['strat_sharpe'], 'screen_spy': ref['screen']['spy_sharpe'],
    'holdout_strat': ref['holdout']['strat_sharpe'], 'holdout_spy': ref['holdout']['spy_sharpe'],
    'bear_strat': ref['bear']['strat_sharpe'], 'bear_spy': ref['bear']['spy_sharpe'],
    'bear_n': ref['bear']['n_days'],
    'full_strat': ref['full']['strat_sharpe'], 'full_spy': ref['full']['spy_sharpe'],
    'cum_strat': ref['full']['strat_cum'], 'cum_spy': ref['full']['spy_cum'],
    'mdd_strat': ref['full']['strat_maxdd'], 'mdd_spy': ref['full']['spy_maxdd'],
}
ok = 0
for key in mine:
    a, b = mine[key], theirs[key]
    good = (a == b) if isinstance(a, int) else abs(a - b) < 5e-4
    ok += int(good)
    print(f"{key:16s} mine={a!r:>22} theirs={b!r:>22} {'OK' if good else 'MISMATCH'}")
print(f'RECHECK: {ok}/{len(mine)} match')
json.dump({'mine': mine, 'theirs': theirs, 'match': ok, 'total': len(mine)},
          open('recheck_turnaround.json', 'w'), indent=2)
