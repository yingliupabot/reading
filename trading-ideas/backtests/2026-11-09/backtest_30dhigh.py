"""r13-30d-high: 30-Day High Proximity Long/Short (AlphaPilot 2026-11-01).
score = close / max(close, 30 trading days). Rebalance every 5 trading days:
long top 20% / short bottom 20%, equal weight, hold 5 trading days.
Universe: 2026-11-08 S&P 500 constituents (survivorship bias disclosed)."""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
import lib

close = pd.read_pickle('panel_close.pkl')
panel_all = close
spy_px = panel_all['SPY'].dropna()
close = close.loc[spy_px.index]
sp500 = [t for t in open('../2026-11-08-daily-digging/sp500_tickers.txt').read().split()
         if t in close.columns and t != 'SPY']
close = close[sp500]
dret = close.pct_change()
spy_ret_d = spy_px.pct_change()

# score at each trading day: close / rolling 30-day max close (incl. today)
roll_max = close.rolling(30, min_periods=30).max()
score = close / roll_max

# rebalance every 5 trading days: formation at day i, hold days i+1..i+5 (T+1 execution)
days = close.index
strat = pd.Series(0.0, index=days)
legs = 0
pos = pd.Series(0.0, index=close.columns)
for i in range(30, len(days) - 5, 5):
    s = score.iloc[i].dropna()
    if len(s) < 10:
        continue
    s_sorted = s.sort_values(ascending=False, kind='mergesort')
    k = max(1, int(round(len(s_sorted) * 0.20)))
    longs = list(s_sorted.index[:k])
    shorts = list(s_sorted.index[-k:])
    new = pd.Series(0.0, index=close.columns)
    new.loc[longs] += 1.0 / len(longs)
    new.loc[shorts] -= 1.0 / len(shorts)
    turn = 0.5 * float(np.abs(new.values - pos.values).sum())
    legs += int(((new != 0) & (pos == 0)).sum()) + int(((new == 0) & (pos != 0)).sum())
    for dpos in range(i + 1, i + 6):
        r = float(np.nansum(new.values * dret.iloc[dpos].values))
        if dpos == i + 1:
            r -= lib.COST * turn
        strat.iloc[dpos] += r
    pos = new
strat = strat.loc['2006-03-01':'2026-10-31']
spy_s = spy_px.loc[strat.index[0]:strat.index[-1]]
print('legs:', legs, 'window:', strat.index[0].date(), '->', strat.index[-1].date())
rep = lib.report('r13-30d-high', strat, strat, 252, spy_s,
                 spy_ret_d.loc[strat.index[0]:strat.index[-1]],
                 legs, '2006-03->2026-10 daily')
print(json.dumps(rep, indent=1, default=str))
json.dump(rep, open('results_30dhigh.json', 'w'), indent=1, default=str)
