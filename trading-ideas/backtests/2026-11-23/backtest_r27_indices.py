"""r27 option-hedge follow-ups — pure CBOE index tests (PRE_REGISTER §2-§3).
Order (user-approved 2026-11-22 evening): CALD -> PUTD -> PPUT3M -> VPD.
Each: CBOE total-return index levels -> month-end monthly returns,
5bps/roll-event cost on methodology roll days, SPY baseline same window,
80/20 split + bear segment via lib.report. Stops at first compliant.
"""
import pandas as pd, numpy as np, json, sys, calendar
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

def third_friday(year, month):
    """Calendar date of the 3rd Friday of a month."""
    c = calendar.monthcalendar(year, month)
    # Friday = index 4; first week may lack a Friday (0)
    fridays = [w[calendar.FRIDAY] for w in c if w[calendar.FRIDAY] != 0]
    return pd.Timestamp(year, month, fridays[2])

def expiry_day(trading_days, year, month):
    """Last trading day on/before the 3rd Friday (standard SPX expiry).
    Returns None if the series starts after that Friday (e.g. PPUT3M Mar 2004)."""
    tf = third_friday(year, month)
    past = trading_days[trading_days <= tf]
    if len(past) == 0:
        return None
    return past[-1]

def roll_days_cald_putd(trading_days):
    """5 roll days/month: expiry + preceding 4 trading days."""
    days = pd.DatetimeIndex(trading_days)
    out = []
    for (y, m) in sorted(set(zip(days.year, days.month))):
        exp = expiry_day(days, y, m)
        if exp is None:
            continue
        pos = days.get_loc(exp)
        out.extend(days[max(0, pos - 4):pos + 1])
    return pd.DatetimeIndex(sorted(set(out)))

def roll_days_pput3m(trading_days):
    """Quarterly roll: 3rd Friday of Mar/Jun/Sep/Dec."""
    days = pd.DatetimeIndex(trading_days)
    out = []
    for (y, m) in sorted(set(zip(days.year, days.month))):
        if m in (3, 6, 9, 12):
            exp = expiry_day(days, y, m)
            if exp is not None:
                out.append(exp)
    return pd.DatetimeIndex(sorted(set(out)))

def roll_days_monthly(trading_days):
    """Last TRADING day of each month (VPD monthly roll).
    NOTE: resample('M').last().index returns calendar month-ends, which fall
    on weekends/holidays ~30% of the time and would silently drop those
    rolls on intersection. Take the last observed trading day per month
    instead (same bug existed in the r26 helper; there it cost ~69 of 251
    monthly 5bps deductions, ~0.01 Sharpe — verdicts unaffected)."""
    days = pd.DatetimeIndex(trading_days)
    s = pd.Series(days, index=days)
    return pd.DatetimeIndex(s.resample('M').last().values)

def build(ticker, roll_fn):
    px = load_cboe(ticker)
    dr = px.pct_change(fill_method=None).dropna()
    roll = roll_fn(dr.index)
    net = dr.copy()
    idx = net.index.intersection(roll)
    net.loc[idx] = net.loc[idx] - 0.0005
    m = (1 + net).resample('M').prod() - 1
    m.index = m.index.to_period('M')
    return net, m, len(idx)

ITEMS = [
    ('r27-cald', 'CALD', roll_days_cald_putd, '2006-01'),
    ('r27-putd', 'PUTD', roll_days_cald_putd, '2006-01'),
    ('r27-pput3m', 'PPUT3M', roll_days_pput3m, '2006-01'),
    ('r27-vpd', 'VPD', roll_days_monthly, '2007-11'),
]

WINDOW_END = pd.Period('2026-11', 'M')
results = {}
for item_id, ticker, roll_fn, start in ITEMS:
    net_d, m, n_roll = build(ticker, roll_fn)
    start_p = pd.Period(start, 'M')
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

json.dump(results, open('results_r27.json', 'w'), indent=1, default=str)
print('done. tested:', len(results))
