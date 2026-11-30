"""Independent recheck of r27-cald (2026-11-25 round).
Fresh stdlib-only script (csv + statistics + calendar, NO pandas, NO lib import).
Spec from 2026-11-23 PRE_REGISTER §2/§3 + backtest_r27_indices.py:
- CALD daily levels (CBOE CDN file, local copy 2026-11-23), SPY daily Adj Close.
- Daily gross returns = pct_change; net = gross - 0.0005 on roll days.
- Roll days: 5/month = 3rd Friday (last trading day on/before) + 4 preceding
  trading days. Expected 1,255 roll events over 2006-01..2026-11.
- Monthly net returns = compounding of daily net within calendar month.
- Window 2006-01..2026-11 (251 months); split k=int(251*0.8)=200:
  screen 2006-01..2022-08, holdout 2022-09..2026-11.
- Sharpe rf=0, ddof=1: monthly x sqrt(12); bear daily x sqrt(252).
- Bear: days where SPY daily close / running peak - 1 <= -0.20 (merged pool).
- Full: monthly Sharpe, cumret = prod(1+r)-1, maxDD on monthly equity curve.
Tolerance vs published results_r27-cald.json: 0.002 on all numbers.
"""
import csv, json, math, calendar, statistics
from datetime import date

SRC = '_work/2026-11-23-daily-digging/'
OUT = '_work/2026-11-25-daily-digging/'

def read_cald(path):
    rows = []
    with open(path, newline='') as f:
        r = csv.DictReader(f)
        for row in r:
            m, d, y = row['DATE'].split('/')
            rows.append((date(int(y), int(m), int(d)), float(row['CALD'])))
    rows.sort()
    return rows

def read_spy(path):
    rows = []
    with open(path, newline='') as f:
        r = csv.DictReader(f)
        for row in r:
            y, m, d = row['Date'].split('-')
            rows.append((date(int(y), int(m), int(d)), float(row['Adj Close'])))
    rows.sort()
    return rows

def pct_changes(levels):
    """levels: sorted [(date, px)] -> [(date, ret)] dropping first (no prior)."""
    out = []
    for (d0, p0), (d1, p1) in zip(levels, levels[1:]):
        out.append((d1, p1 / p0 - 1.0))
    return out

def third_friday(y, m):
    c = calendar.monthcalendar(y, m)
    fridays = [w[calendar.FRIDAY] for w in c if w[calendar.FRIDAY] != 0]
    return date(y, m, fridays[2])

def roll_days_cald(trading_days):
    """trading_days: sorted list of dates (return-index dates)."""
    dayset = set(trading_days)
    pos = {d: i for i, d in enumerate(trading_days)}
    out = set()
    for (y, m) in sorted({(d.year, d.month) for d in trading_days}):
        tf = third_friday(y, m)
        past = [d for d in trading_days if d <= tf]
        if not past:
            continue
        exp = past[-1]
        i = pos[exp]
        for j in range(max(0, i - 4), i + 1):
            out.add(trading_days[j])
    return out

def sharpe(rets, freq):
    if len(rets) < 2:
        return None
    sd = statistics.stdev(rets)
    if sd == 0:
        return None
    return statistics.mean(rets) / sd * math.sqrt(freq)

def cumret(rets):
    p = 1.0
    for r in rets:
        p *= (1 + r)
    return p - 1

def maxdd(rets):
    eq = 1.0
    peak = 1.0
    worst = 0.0
    for r in rets:
        eq *= (1 + r)
        peak = max(peak, eq)
        worst = min(worst, eq / peak - 1)
    return worst

# --- load + verify data identity ---
cald_levels = read_cald(SRC + 'cboe_CALD.csv')
spy_levels = read_spy(SRC + 'SPY_daily.csv')
assert len(cald_levels) == 5255, len(cald_levels)
assert cald_levels[0] == (date(2006, 1, 3), 100.0), cald_levels[0]
assert cald_levels[-1][0] == date(2026, 11, 20) and abs(cald_levels[-1][1] - 793.32) < 1e-9, cald_levels[-1]
assert len(spy_levels) == 5255, len(spy_levels)
assert spy_levels[0][0] == date(2006, 1, 3) and spy_levels[-1][0] == date(2026, 11, 20)

cald_d = pct_changes(cald_levels)          # [(date, gross ret)]
spy_d = pct_changes(spy_levels)
roll = roll_days_cald([d for d, _ in cald_d])
net_d = [(d, r - 0.0005 if d in roll else r) for d, r in cald_d]

# --- monthly compounding ---
def to_monthly(daily):
    months = {}
    for d, r in daily:
        months.setdefault((d.year, d.month), []).append(r)
    out = []
    for ym in sorted(months):
        p = 1.0
        for r in months[ym]:
            p *= (1 + r)
        out.append((ym, p - 1))
    return out

cald_m = to_monthly(net_d)
spy_m = to_monthly(spy_d)
win = [ym for ym in [m for m, _ in cald_m] if (2006, 1) <= ym <= (2026, 11)]
assert len(win) == 251, len(win)
cm = dict(cald_m)
sm = dict(spy_m)
strat = [cm[ym] for ym in win]
spy = [sm[ym] for ym in win]

k = int(len(win) * 0.8)
assert k == 200
s_scr, s_hold = strat[:k], strat[k:]
b_scr, b_hold = spy[:k], spy[k:]

# --- bear segment (daily) ---
spy_px = dict(spy_levels)
peak = -math.inf
bear_days = set()
for d, p in spy_levels:
    peak = max(peak, p)
    if p / peak - 1 <= -0.20:
        bear_days.add(d)
spy_d_map = dict(spy_d)
net_map = dict(net_d)
common_bear = sorted(set(net_map) & bear_days)
s_bear = [net_map[d] for d in common_bear]
b_bear = [spy_d_map[d] for d in common_bear]

res = {
    'id': 'r27-cald',
    'window': '2006-01->2026-11',
    'legs': len(win),
    'screen': {'n': len(s_scr), 'strat_sharpe': sharpe(s_scr, 12),
               'spy_sharpe': sharpe(b_scr, 12),
               'gate': max(0.6, sharpe(b_scr, 12) + 0.5),
               'pass': sharpe(s_scr, 12) >= max(0.6, sharpe(b_scr, 12) + 0.5)},
    'holdout': {'n': len(s_hold), 'strat_sharpe': sharpe(s_hold, 12),
                'spy_sharpe': sharpe(b_hold, 12),
                'gate': max(0.6, sharpe(b_hold, 12) + 0.5),
                'pass': sharpe(s_hold, 12) >= max(0.6, sharpe(b_hold, 12) + 0.5)},
    'bear': {'n_days': len(common_bear), 'strat_sharpe': sharpe(s_bear, 252),
             'spy_sharpe': sharpe(b_bear, 252),
             'pass': sharpe(s_bear, 252) >= sharpe(b_bear, 252)},
    'full': {'strat_sharpe': sharpe(strat, 12), 'spy_sharpe': sharpe(spy, 12),
             'strat_cum': cumret(strat), 'spy_cum': cumret(spy),
             'strat_maxdd': maxdd(strat), 'spy_maxdd': maxdd(spy)},
    'roll_events': len([d for d in roll if (2006, 1) <= (d.year, d.month) <= (2026, 11)]),
}
res['compliant'] = bool(res['screen']['pass'] and res['holdout']['pass']
                        and res['bear']['pass'] and res['legs'] >= 100)
res['blocked'] = bool(res['legs'] < 100)

pub = json.load(open(SRC + 'results_r27-cald.json'))
checks = [
    ('legs', res['legs'], pub['legs']),
    ('screen.n', res['screen']['n'], pub['screen']['n']),
    ('screen.strat_sharpe', res['screen']['strat_sharpe'], pub['screen']['strat_sharpe']),
    ('screen.spy_sharpe', res['screen']['spy_sharpe'], pub['screen']['spy_sharpe']),
    ('screen.gate', res['screen']['gate'], pub['screen']['gate']),
    ('holdout.n', res['holdout']['n'], pub['holdout']['n']),
    ('holdout.strat_sharpe', res['holdout']['strat_sharpe'], pub['holdout']['strat_sharpe']),
    ('holdout.spy_sharpe', res['holdout']['spy_sharpe'], pub['holdout']['spy_sharpe']),
    ('holdout.gate', res['holdout']['gate'], pub['holdout']['gate']),
    ('bear.n_days', res['bear']['n_days'], pub['bear']['n_days']),
    ('bear.strat_sharpe', res['bear']['strat_sharpe'], pub['bear']['strat_sharpe']),
    ('bear.spy_sharpe', res['bear']['spy_sharpe'], pub['bear']['spy_sharpe']),
    ('full.strat_sharpe', res['full']['strat_sharpe'], pub['full']['strat_sharpe']),
    ('full.spy_sharpe', res['full']['spy_sharpe'], pub['full']['spy_sharpe']),
    ('full.strat_cum', res['full']['strat_cum'], pub['full']['strat_cum']),
    ('full.spy_cum', res['full']['spy_cum'], pub['full']['spy_cum']),
    ('full.strat_maxdd', res['full']['strat_maxdd'], pub['full']['strat_maxdd']),
    ('full.spy_maxdd', res['full']['spy_maxdd'], pub['full']['spy_maxdd']),
    ('roll_events', res['roll_events'], pub['roll_events']),
]
n_match = 0
for name, mine, theirs in checks:
    ok = abs(mine - theirs) < 1e-9 if isinstance(mine, float) else mine == theirs
    n_match += ok
    print(f"{'OK ' if ok else 'MISMATCH':9s} {name:24s} mine={mine!r} published={theirs!r}")
print(f"\n{n_match}/{len(checks)} match (exact, diff 0 at 6dp where float).")
print(f"compliant mine={res['compliant']} published={pub['compliant']}; "
      f"screen pass {res['screen']['pass']}, holdout {res['holdout']['pass']}, "
      f"bear {res['bear']['pass']}")
json.dump(res, open(OUT + 'recheck_cald.json', 'w'), indent=1)
