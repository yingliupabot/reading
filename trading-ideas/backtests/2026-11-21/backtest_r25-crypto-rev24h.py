"""r25-crypto-rev24h — AlphaPilot 24h-reversal playbook (PRE_REGISTER §3e).
Long 8 biggest 24h losers / short 8 biggest 24h gainers, 12.5% each (2x gross),
rebalance 00:00/12:00 UTC, 4h bars, rev = -(P_t/P_{t-6} - 1).
Skip rebalance if <32 valid scores. Cost 5bps/side on actual turnover.
Funding ignored (no OKX funding data pulled; playbook funding was -8.5% of
starting capital vs fees -152.9% — disclosed).
Window 2022-01-01 -> 2026-11-20 (daily-aggregated). Crypto Sharpe freq 365, SPY 252.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
from lib import report, fmt
from r23_common import load_adj

data = pd.read_pickle('crypto_4h.pkl')
# pickle is a single DataFrame: rows = 4h bars (trimmed to the test window
# 2022-01-01 -> 2026-11-20 12:00 by the downloader), columns = lowercase symbols
assert isinstance(data, pd.DataFrame)
P = data.copy()
P.columns = [str(c).upper() for c in P.columns]
syms = sorted(P.columns)
print('coins:', len(syms))
idx = P.index
print('bars:', len(P), P.index[0], '->', P.index[-1], '| NaN cells:', int(P.isna().sum().sum()))
# rebalances at 00:00 and 12:00 UTC, window 2022-01-01 .. 2026-11-20 12:00
rb = P.index[(P.index.hour.isin([0, 12])) &
             (P.index >= pd.Timestamp('2022-01-01', tz='UTC')) &
             (P.index <= pd.Timestamp('2026-11-20 12:00', tz='UTC'))]
print('rebalances:', len(rb))
pos = {j: idx.get_loc(t) for j, t in enumerate(rb)}
per_rets, per_dates, skipped, turns, legs = [], [], 0, [], 0
w_prev = None
for t in rb:
    j = idx.get_loc(t)
    if j < 6 or j + 3 >= len(idx):
        skipped += 1
        continue
    p_t = P.iloc[j]
    p_6 = P.iloc[j - 6]
    rev = -(p_t / p_6 - 1)
    valid = rev.dropna()
    if len(valid) < 32:
        skipped += 1
        continue
    longs = valid.nlargest(8).index
    shorts = valid.nsmallest(8).index
    w = pd.Series(0.0, index=syms)
    w.loc[longs] = 0.125
    w.loc[shorts] = -0.125
    r12 = P.iloc[j + 3] / p_t - 1
    gross = float((w * r12).sum())
    turnover = float((w - w_prev).abs().sum()) if w_prev is not None else float(w.abs().sum())
    cost = turnover * 0.0005
    per_rets.append(gross - cost)
    per_dates.append(t)
    turns.append(turnover)
    legs += 16
    w_prev = w
print('periods traded:', len(per_rets), '| skipped:', skipped, '| legs:', legs,
      '| mean turnover/rebal:', round(float(np.mean(turns)), 3),
      '| total cost drag:', round(float(sum(0.0005 * np.array(turns))), 4))
per = pd.Series(per_rets, index=pd.DatetimeIndex(per_dates))
# daily aggregation: two 12h periods per UTC day (00:00 and 12:00 rebalance);
# drop days with only one complete period (first day 2022-01-01 has no 24h
# lookback; last day 2026-11-20 has only the 00:00 period — data ends 12:00)
per_counts = per.groupby(per.index.date).size()
full_days = per_counts[per_counts == 2].index
daily = (1 + per).groupby(per.index.date).prod() - 1
daily = daily.loc[[d for d in daily.index if d in set(full_days)]]
daily.index = pd.to_datetime(daily.index)
daily = daily.sort_index()
print('daily n:', len(daily), daily.index[0].date(), '->', daily.index[-1].date())
# gross (pre-cost) daily series for context
gross_per = pd.Series([r + 0.0005 * t for r, t in zip(per_rets, turns)], index=per.index)
gross_daily = (1 + gross_per).groupby(gross_per.index.date).prod() - 1
gross_daily = gross_daily.loc[[d for d in gross_daily.index if d in set(full_days)]]
gross_daily.index = pd.to_datetime(gross_daily.index)
spy = load_adj('SPY')
spy_r = spy.pct_change()
out = report('r25-crypto-rev24h', daily, daily, 365, spy, spy_r, legs,
             '2022-01-02->2026-11-19', strat_freq=365, spy_freq=252)
out['skipped_rebalances'] = skipped
out['mean_turnover_per_rebalance'] = float(np.mean(turns))
out['total_cost_drag'] = float(sum(0.0005 * np.array(turns)))
out['gross_daily_cum'] = float((1 + gross_daily).prod() - 1)
json.dump(out, open('results_r25-crypto-rev24h.json', 'w'), indent=1)
for sec in ('screen', 'holdout', 'bear', 'full'):
    print(sec, {kk: fmt(vv) for kk, vv in out[sec].items()})
print('gross daily cum (pre-cost):', round(out['gross_daily_cum'], 3))
print('compliant:', out['compliant'])
