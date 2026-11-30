"""r26 option-hedge round — pure CBOE index tests (PRE_REGISTER §2).
Items 1-4, 6-9, 11-13 in user-approved order. Each: CBOE total-return index
levels -> month-end monthly returns, 5bps/roll cost, SPY baseline same window,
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
    col = d.columns[0]
    return d[col].astype(float)

def month_ends(idx):
    s = pd.Series(1, index=idx)
    return s.resample('M').last().index

def build(ticker, weekly=False):
    """Daily net returns + monthly net returns for a CBOE index."""
    px = load_cboe(ticker)
    dr = px.pct_change(fill_method=None).dropna()
    # roll days: month-end (monthly indices) or each Friday (WPUT)
    if weekly:
        roll = dr.index[dr.index.weekday == 4]
        # use last trading day of each week instead of calendar Friday
        wk = dr.resample('W-FRI').last().index
        roll = pd.DatetimeIndex(wk)
    else:
        roll = pd.DatetimeIndex(month_ends(dr.index))
    net = dr.copy()
    net.loc[net.index.intersection(roll)] -= 0.0005
    m = (1 + net).resample('M').prod() - 1
    m.index = m.index.to_period('M')
    return net, m

ITEMS = [
    ('r25-collar-cll', 'CLL', False, '2008-08'),
    ('r26-bxmd', 'BXMD', False, '2006-01'),
    ('r26-bxmc', 'BXMC', False, '2006-01'),
    ('r26-putvm', 'PUTVM', False, '2006-01'),
    ('r26-wput', 'WPUT', True, '2006-01'),
    ('r26-puty', 'PUTY', False, '2006-01'),
    ('r26-cmbo', 'CMBO', False, '2006-01'),
    ('r26-cllz', 'CLLZ', False, '2006-01'),
    ('r26-cndr', 'CNDR', False, '2006-01'),
    ('r26-bfly', 'BFLY', False, '2006-01'),
    ('r26-pput', 'PPUT', False, '2006-01'),
]

WINDOW_END = pd.Period('2026-11', 'M')
results = {}
for item_id, ticker, weekly, start in ITEMS:
    net_d, m = build(ticker, weekly)
    start_p = pd.Period(start, 'M')
    m = m[(m.index >= start_p) & (m.index <= WINDOW_END)]
    spy_m = (1 + SPY_D).resample('M').prod() - 1
    spy_m.index = spy_m.index.to_period('M')
    spy_m = spy_m[(spy_m.index >= start_p) & (spy_m.index <= WINDOW_END)]
    # align: strategy months must exist in SPY months (both end 2026-11)
    common = m.index.intersection(spy_m.index)
    m, spy_m = m.loc[common], spy_m.loc[common]
    legs = len(m)
    out = report(item_id, net_d, m, 12, SPY, spy_m, legs,
                 f'{common[0]}->{common[-1]}')
    results[item_id] = out
    print(f"== {item_id} ({ticker}) n={legs} "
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

json.dump(results, open('results_r26-indices.json', 'w'), indent=1, default=str)
print('done. tested:', len(results))
