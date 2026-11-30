"""Independent recheck of r26-puty (2026-11-28 round).
Fresh stdlib-only implementation, no import of the original lib.py or
backtest_r26_indices.py. Recomputes from raw CSVs:
  - PUTY daily levels (cboe_PUTY.csv, 1986-06-30 -> 2026-11-20)
  - SPY daily Adj Close (SPY_daily.csv, 2006-01-03 -> 2026-11-20)
Rules replicated from the original (PRE_REGISTER 2026-11-22):
  - monthly roll: subtract 0.0005 from the daily net return on the
    CALENDAR month-end date, but only when that date is a trading day
    (original code quirk: resample('M').last().index yields calendar
    month ends; months ending on a weekend/holiday get no cost)
  - monthly returns: compound daily net returns within each calendar month
  - window 2006-01 -> 2026-11, common months only
  - split 80/20 by count: first int(251*0.8)=200 screen, last 51 holdout
  - Sharpe rf=0, mean/std(ddof=1)*sqrt(freq); monthly freq 12
  - bear segment: days where SPY close drawdown from running peak <= -20%,
    daily returns, Sharpe *sqrt(252)
  - full: cumret + maxdd on monthly series
Compares every metric to results_r26-puty.json (2026-11-22) at 1e-9.
"""
import csv, json, math
from datetime import date

SRC = '_work/2026-11-22-daily-digging'
OUT = '_work/2026-11-28-daily-digging'

def parse_date(s):
    s = s.strip()
    if '/' in s:
        m, d, y = s.split('/')
        return date(int(y), int(m), int(d))
    y, m, d = s.split('-')
    return date(int(y), int(m), int(d))

def load_levels(path, valcol=1):
    rows = []
    with open(path, newline='') as f:
        r = csv.reader(f)
        header = next(r)
        for row in r:
            if not row or row[0].strip() == '':
                continue
            rows.append((parse_date(row[0]), float(row[valcol])))
    rows.sort()
    return rows

def pct_changes(levels):
    out = []
    for i in range(1, len(levels)):
        out.append((levels[i][0], levels[i][1] / levels[i - 1][1] - 1))
    return out

def sharpe(rets, freq):
    xs = [x for x in rets if x is not None and not math.isnan(x)]
    n = len(xs)
    if n < 2:
        return None
    mean = sum(xs) / n
    var = sum((x - mean) ** 2 for x in xs) / (n - 1)
    sd = math.sqrt(var)
    if sd == 0:
        return None
    return mean / sd * math.sqrt(freq)

def cumret(rets):
    p = 1.0
    for x in rets:
        p *= (1 + x)
    return p - 1

def maxdd(rets):
    eq = 1.0
    peak = 1.0
    worst = 0.0
    for x in rets:
        eq *= (1 + x)
        peak = max(peak, eq)
        worst = min(worst, eq / peak - 1)
    return worst

# ---- load ----
puty_levels = load_levels(f'{SRC}/cboe_PUTY.csv')
spy_levels = load_levels(f'{SRC}/SPY_daily.csv')
puty_dr = pct_changes(puty_levels)          # (date, ret)
spy_dr = pct_changes(spy_levels)            # (date, ret)

# ---- roll days: ORIGINAL CODE QUIRK (verified against lib.build) ----
# month_ends() in the original returns resample('M').last().index, i.e.
# CALENDAR month-end dates (e.g. 2006-01-31), not the last trading day.
# The cost is then subtracted only where that calendar date is a trading
# day in dr.index: months whose calendar end falls on a weekend/holiday
# get NO cost charged. Replicating the code as-run, not the intended rule.
import calendar as _cal
puty_dates = set(d for d, _ in puty_dr)
roll_dates = set()
for (y, m) in sorted(set((d.year, d.month) for d, _ in puty_dr)):
    last_cal = date(y, m, _cal.monthrange(y, m)[1])
    if last_cal in puty_dates:
        roll_dates.add(last_cal)
puty_net = [(d, r - 0.0005 if d in roll_dates else r) for d, r in puty_dr]

# ---- monthly compounding ----
def to_monthly(daily):
    months = {}
    order = []
    for d, r in daily:
        k = (d.year, d.month)
        if k not in months:
            months[k] = 1.0
            order.append(k)
        months[k] *= (1 + r)
    return [(k, months[k] - 1) for k in order]

puty_m = to_monthly(puty_net)
spy_m = to_monthly(spy_dr)
puty_md = dict(puty_m)
spy_md = dict(spy_m)
common = sorted(set(puty_md) & set(spy_md))
common = [k for k in common if (2006, 1) <= k <= (2026, 11)]
strat = [puty_md[k] for k in common]
spy = [spy_md[k] for k in common]
assert common[0] == (2006, 1) and common[-1] == (2026, 11), (common[0], common[-1])
n = len(strat)
k = int(n * 0.8)

# ---- bear mask on SPY daily close ----
peak = None
bear_dates = set()
for d, px in spy_levels:
    peak = px if peak is None else max(peak, px)
    if px / peak - 1 <= -0.20:
        bear_dates.add(d)
puty_net_d = dict(puty_net)
spy_dr_d = dict(spy_dr)
idx = sorted(set(puty_net_d) & bear_dates)
s_bear = [puty_net_d[d] for d in idx]
b_bear = [spy_dr_d[d] for d in idx if d in spy_dr_d]
# NOTE: original code: b_bear = pct_change series .loc[idx] — NaN on first SPY
# date dropped by sharpe(); our dict excludes the first date already (no pct).
assert len(s_bear) == len(b_bear), (len(s_bear), len(b_bear))

got = {
    'legs': n,
    'n_native': n,
    'window': f"{common[0][0]:04d}-{common[0][1]:02d}->{common[-1][0]:04d}-{common[-1][1]:02d}",
    'screen': {'n': k,
               'strat_sharpe': sharpe(strat[:k], 12),
               'spy_sharpe': sharpe(spy[:k], 12)},
    'holdout': {'n': n - k,
                'strat_sharpe': sharpe(strat[k:], 12),
                'spy_sharpe': sharpe(spy[k:], 12)},
    'bear': {'n_days': len(s_bear),
             'strat_sharpe': sharpe(s_bear, 252),
             'spy_sharpe': sharpe(b_bear, 252)},
    'full': {'strat_sharpe': sharpe(strat, 12),
             'spy_sharpe': sharpe(spy, 12),
             'strat_cum': cumret(strat),
             'spy_cum': cumret(spy),
             'strat_maxdd': maxdd(strat),
             'spy_maxdd': maxdd(spy)},
}
got['screen']['gate'] = max(0.6, got['screen']['spy_sharpe'] + 0.5)
got['holdout']['gate'] = max(0.6, got['holdout']['spy_sharpe'] + 0.5)
got['screen']['pass'] = got['screen']['strat_sharpe'] >= got['screen']['gate']
got['holdout']['pass'] = got['holdout']['strat_sharpe'] >= got['holdout']['gate']
got['bear']['pass'] = got['bear']['strat_sharpe'] >= got['bear']['spy_sharpe']
got['compliant'] = bool(got['screen']['pass'] and got['holdout']['pass']
                        and got['bear']['pass'] and n >= 100)
got['blocked'] = bool(n < 100)

orig = json.load(open(f'{SRC}/results_r26-puty.json'))

def cmp(path, a, b, tol=1e-9):
    ok = (a is None and b is None) or (a is not None and b is not None and abs(a - b) <= tol)
    return ok, path, a, b

checks = []
checks.append(cmp('legs', got['legs'], orig['legs']))
checks.append(cmp('n_native', got['n_native'], orig['n_native']))
checks.append(('window', got['window'], orig['window'], got['window'] == orig['window']))
for seg in ('screen', 'holdout'):
    for m in ('n', 'strat_sharpe', 'spy_sharpe', 'gate'):
        checks.append(cmp(f'{seg}.{m}', got[seg][m], orig[seg][m]))
    checks.append((f'{seg}.pass', got[seg]['pass'], orig[seg]['pass'],
                   got[seg]['pass'] == orig[seg]['pass']))
for m in ('n_days', 'strat_sharpe', 'spy_sharpe'):
    checks.append(cmp(f'bear.{m}', got['bear'][m], orig['bear'][m]))
checks.append(('bear.pass', got['bear']['pass'], orig['bear']['pass'],
               got['bear']['pass'] == orig['bear']['pass']))
for m in ('strat_sharpe', 'spy_sharpe', 'strat_cum', 'spy_cum', 'strat_maxdd', 'spy_maxdd'):
    checks.append(cmp(f'full.{m}', got['full'][m], orig['full'][m]))
checks.append(('compliant', got['compliant'], orig['compliant'],
               got['compliant'] == orig['compliant']))
checks.append(('blocked', got['blocked'], orig['blocked'],
               got['blocked'] == orig['blocked']))

bad = [c for c in checks if not c[0]]
print(f"checks: {len(checks)}, mismatches: {len(bad)}")
for c in checks:
    print(('OK  ' if c[0] else 'FAIL'), c[1], '| got', c[2], '| orig', c[3])
print('GOT:', json.dumps(got, indent=1))
json.dump({'got': got, 'orig': orig,
           'checks': [{'path': c[1], 'ok': bool(c[0]), 'got': c[2], 'orig': c[3]} for c in checks],
           'mismatches': len(bad)},
          open(f'{OUT}/recheck_r26-puty.json', 'w'), indent=1, default=str)
print('MISMATCHES:', len(bad))
