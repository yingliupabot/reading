"""r27 continuation — BXM / BXY / PUT standalone CBOE index tests
(PRE_REGISTER §0 items 5-7). Same method as backtest_r27_indices.py §3:
monthly returns from month-end levels, 5bps per monthly roll on the last
TRADING day of the month (fixed helper), SPY baseline same window,
80/20 split + bear segment via lib.report. Stops at first compliant.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
from lib import report, fmt

BASE = '.'
SPY = pd.read_csv(f'{BASE}/SPY_daily.csv', index_col=0, parse_dates=True)['Adj Close']
SPY = SPY.sort_index()
SPY_D = SPY.pct_change(fill_method=None).dropna()

def load_cboe(ticker):
    d = pd.read_csv(f'{BASE}/cboe_{ticker}.csv', parse_dates=['DATE'])
    d = d.set_index('DATE').sort_index()
    return d[d.columns[0]].astype(float)

def roll_days_monthly(trading_days):
    days = pd.DatetimeIndex(trading_days)
    s = pd.Series(days, index=days)
    return pd.DatetimeIndex(s.resample('M').last().values)

def build(ticker, daily_start=None, start_p=None, end_p=None):
    px = load_cboe(ticker)
    if daily_start is not None:
        # drop sparse pre-history (PUT: scattered points before 2007-01-03)
        px = px[px.index >= pd.Timestamp(daily_start)]
    dr = px.pct_change(fill_method=None).dropna()
    roll = roll_days_monthly(dr.index)
    net = dr.copy()
    idx = net.index.intersection(roll)
    net.loc[idx] = net.loc[idx] - 0.0005
    m = (1 + net).resample('M').prod() - 1
    m.index = m.index.to_period('M')
    # guard against the empty-bin trap: every window month must have data
    if start_p is not None:
        win = m[(m.index >= start_p) & (m.index <= end_p)]
        expect = (end_p.year - start_p.year) * 12 + (end_p.month - start_p.month) + 1
        assert len(win) == expect, f'{ticker}: {len(win)} window months, expected {expect}'
        assert not win.isna().any(), f'{ticker}: NaN monthly return in window'
        n_roll_win = len([r for r in roll if start_p <= r.to_period('M') <= end_p])
    else:
        n_roll_win = len(idx)
    return net, m, n_roll_win

ITEMS = [
    ('r27-bxm', 'BXM', '2006-01', None),
    ('r27-bxy', 'BXY', '2006-01', None),
    ('r27-put', 'PUT', '2007-01', '2007-01-01'),
]

WINDOW_END = pd.Period('2026-11', 'M')
results = {}
for item_id, ticker, start, daily_start in ITEMS:
    start_p = pd.Period(start, 'M')
    net_d, m, n_roll = build(ticker, daily_start, start_p, WINDOW_END)
    m = m[(m.index >= start_p) & (m.index <= WINDOW_END)]
    spy_m = (1 + SPY_D).resample('M').prod() - 1
    spy_m.index = spy_m.index.to_period('M')
    spy_m = spy_m[(spy_m.index >= start_p) & (spy_m.index <= WINDOW_END)]
    common = m.index.intersection(spy_m.index)
    m, spy_m = m.loc[common], spy_m.loc[common]
    legs = len(m)
    out = report(item_id, net_d, m, 12, SPY, spy_m, legs,
                 f'{common[0]}->{common[-1]}')
    out['roll_events'] = int(n_roll)
    results[item_id] = out
    print(f"== {item_id} ({ticker}) n={legs} rolls={n_roll} "
          f"screen {fmt(out['screen']['strat_sharpe'])}/{fmt(out['screen']['spy_sharpe'])} "
          f"gate {fmt(out['screen']['gate'])} pass={out['screen']['pass']} | "
          f"holdout {fmt(out['holdout']['strat_sharpe'])}/{fmt(out['holdout']['spy_sharpe'])} "
          f"gate {fmt(out['holdout']['gate'])} pass={out['holdout']['pass']} | "
          f"bear {fmt(out['bear']['strat_sharpe'])}/{fmt(out['bear']['spy_sharpe'])} "
          f"pass={out['bear']['pass']} | full {fmt(out['full']['strat_sharpe'])}/{fmt(out['full']['spy_sharpe'])} "
          f"cum {fmt(out['full']['strat_cum']*100,1)}%/{fmt(out['full']['spy_cum']*100,1)}% "
          f"mdd {fmt(out['full']['strat_maxdd']*100,1)}% | COMPLIANT={out['compliant']}")
    print(f"   screen months: {m.index[0]}..{m.index[int(len(m)*0.8)-1]} "
          f"({int(len(m)*0.8)}), holdout: {m.index[int(len(m)*0.8)]}..{m.index[-1]} ({len(m)-int(len(m)*0.8)})")
    json.dump(out, open(f'results_{item_id}.json', 'w'), indent=1, default=str)
    if out['compliant']:
        print(f"*** COMPLIANT: {item_id} — stopping per PRE_REGISTER §0 ***")
        break

json.dump(results, open('results_r27_cboe3.json', 'w'), indent=1, default=str)
print('done. tested:', len(results))
