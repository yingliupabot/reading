"""INDEPENDENT RECHECK of r27-put (2026-11-23 round). Fresh code: stdlib csv +
statistics only, NO pandas, NO lib import. Spec from PRE_REGISTER.md §3/§3b:
window 2007-01->2026-11 (239 mo); monthly net = compound of daily net within month;
cost 5bps on roll day = last trading day of month; screen = first 191 mo,
holdout = last 48 mo; bear = days where SPY daily close drawdown <= -20%
(running peak, window-restricted); Sharpe rf=0, ddof=1, monthly x sqrt(12),
daily bear x sqrt(252); maxDD on monthly equity curve."""
import csv, json, math, statistics
from datetime import date

SRC = '../2026-11-23-daily-digging'
def parse_put_date(s):
    m, d, y = s.split('/'); return date(int(y), int(m), int(d))

# --- PUT daily ---
rows = []
with open(f'{SRC}/cboe_PUT.csv') as f:
    for r in csv.DictReader(f):
        rows.append((parse_put_date(r['DATE']), float(r['PUT'])))
rows.sort()
rows = [r for r in rows if date(2007,1,3) <= r[0] <= date(2026,11,20)]
assert rows[0][0] == date(2007,1,3) and rows[-1][0] == date(2026,11,20), (rows[0], rows[-1])
maxgap = max((rows[i][0]-rows[i-1][0]).days for i in range(1,len(rows)))
print('PUT daily rows:', len(rows), 'max calendar gap (days):', maxgap)
assert maxgap <= 6, "sparse data inside window!"

# daily gross returns
daily = {}   # date -> gross ret
for i in range(1, len(rows)):
    daily[rows[i][0]] = rows[i][1]/rows[i-1][1] - 1
# roll days: last trading day per (y,m)
bymonth = {}
for d in daily: bymonth.setdefault((d.year, d.month), []).append(d)
rolldays = {max(v) for v in bymonth.values()}
net = {d: (r - 0.0005 if d in rolldays else r) for d, r in daily.items()}
print('roll days:', len(rolldays))

# monthly net returns, ordered
months = sorted(bymonth)
assert len(months) == 239, len(months)
assert months[0] == (2007,1) and months[-1] == (2026,11)
mret = []
for ym in months:
    p = 1.0
    for d in sorted(bymonth[ym]):
        p *= (1 + net[d])
    mret.append(p - 1)

# --- SPY daily ---
srows = []
with open(f'{SRC}/SPY_daily.csv') as f:
    for r in csv.DictReader(f):
        dd = date.fromisoformat(r['Date']); srows.append((dd, float(r['Adj Close'])))
srows.sort()
# NOTE: monthly returns must be computed from the FULL series first (Jan 2007
# monthly return includes the 2007-01-03 return vs 2006-12-29 close), then
# window-sliced. Window-restricting first drops that one daily return.
srows_full = list(srows)
srows = [r for r in srows if date(2007,1,3) <= r[0] <= date(2026,11,20)]
sclose = dict(srows)
sdaily = {}
for i in range(1, len(srows_full)):
    sdaily[srows_full[i][0]] = srows_full[i][1]/srows_full[i-1][1] - 1
sdaily = {d: r for d, r in sdaily.items() if date(2007,1,3) <= d <= date(2026,11,20)}
sbym = {}
for d in sdaily: sbym.setdefault((d.year, d.month), []).append(d)
smret = []
for ym in months:
    p = 1.0
    for d in sorted(sbym[ym]):
        p *= (1 + sdaily[d])
    smret.append(p - 1)

def shp(x, freq):
    return statistics.mean(x)/statistics.stdev(x)*math.sqrt(freq)
def cum(x):
    p = 1.0
    for r in x: p *= (1+r)
    return p - 1
def maxdd(x):
    eq = 1.0; peak = 1.0; worst = 0.0
    for r in x:
        eq *= (1+r); peak = max(peak, eq); worst = min(worst, eq/peak - 1)
    return worst

k = int(239*0.8)
res = {
 'screen': {'n': k, 'strat_sharpe': shp(mret[:k],12), 'spy_sharpe': shp(smret[:k],12)},
 'holdout': {'n': 239-k, 'strat_sharpe': shp(mret[k:],12), 'spy_sharpe': shp(smret[k:],12)},
 'full': {'strat_sharpe': shp(mret,12), 'spy_sharpe': shp(smret,12),
          'strat_cum': cum(mret), 'spy_cum': cum(smret),
          'strat_maxdd': maxdd(mret), 'spy_maxdd': maxdd(smret)},
}
res['screen']['gate'] = max(0.6, res['screen']['spy_sharpe']+0.5)
res['holdout']['gate'] = max(0.6, res['holdout']['spy_sharpe']+0.5)
# bear: window-restricted SPY close, running peak
peak = -1.0; bear_dates = []
for d, c in srows:
    peak = max(peak, c)
    if c/peak - 1 <= -0.20: bear_dates.append(d)
sb = [net[d] for d in bear_dates if d in net]
bb = [sdaily[d] for d in bear_dates if d in sdaily]
res['bear'] = {'n_days': len(sb), 'strat_sharpe': shp(sb,252), 'spy_sharpe': shp(bb,252)}

orig = json.load(open(f'{SRC}/results_r27-put.json'))
tol = 0.002; bad = []
def cmp(path, a, b):
    ok = abs(a-b) <= tol
    print(f"{'OK ' if ok else 'FAIL'} {path}: recheck={a:.6f} orig={b:.6f} diff={a-b:+.6f}")
    if not ok: bad.append(path)
cmp('screen.strat_sharpe', res['screen']['strat_sharpe'], orig['screen']['strat_sharpe'])
cmp('screen.spy_sharpe', res['screen']['spy_sharpe'], orig['screen']['spy_sharpe'])
cmp('screen.gate', res['screen']['gate'], orig['screen']['gate'])
cmp('holdout.strat_sharpe', res['holdout']['strat_sharpe'], orig['holdout']['strat_sharpe'])
cmp('holdout.spy_sharpe', res['holdout']['spy_sharpe'], orig['holdout']['spy_sharpe'])
cmp('holdout.gate', res['holdout']['gate'], orig['holdout']['gate'])
cmp('bear.strat_sharpe', res['bear']['strat_sharpe'], orig['bear']['strat_sharpe'])
cmp('bear.spy_sharpe', res['bear']['spy_sharpe'], orig['bear']['spy_sharpe'])
cmp('full.strat_sharpe', res['full']['strat_sharpe'], orig['full']['strat_sharpe'])
cmp('full.spy_sharpe', res['full']['spy_sharpe'], orig['full']['spy_sharpe'])
cmp('full.strat_cum', res['full']['strat_cum'], orig['full']['strat_cum'])
cmp('full.spy_cum', res['full']['spy_cum'], orig['full']['spy_cum'])
cmp('full.strat_maxdd', res['full']['strat_maxdd'], orig['full']['strat_maxdd'])
cmp('full.spy_maxdd', res['full']['spy_maxdd'], orig['full']['spy_maxdd'])
print('bear n_days: recheck', res['bear']['n_days'], 'orig', orig['bear']['n_days'])
print('screen n:', res['screen']['n'], 'holdout n:', res['holdout']['n'])
print('VERDICT:', 'ALL MATCH' if not bad and res['bear']['n_days']==orig['bear']['n_days'] else f'MISMATCH: {bad}')
json.dump(res, open('recheck_put.json','w'), indent=1)
