"""INDEPENDENT RECHECK of r21-oshaughnessy-trending-value (2026-11-17 round).
Fresh implementation from PRE_REGISTER.md §3j + edgar_common/lib definitions.
Uses pandas ONLY to unpickle/read the same input files (annual_r21.pkl,
panel_close.pkl, SPY_daily.csv, sp500_constituents.csv); NO import of lib,
edgar_common, or the original backtest. All ranking/quantile/returns/math
re-implemented with numpy + stdlib.

Spec recap:
- Universe S&P 500 (annual_r21.pkl), ex Financials / ex Utilities.
- Each May first trading day, latest FY filed before that date.
- Six ratios: P/B=mc/equity; P/E=p/EPS (EPS=ni/shares_wa); P/S=mc/rev;
  EBITDA/EV ((ebit+dda)/(mc+total_debt-cash)); P/CF=mc/cfo;
  shareholder yield = div/mc + (sh_wa_prev-sh_wa)/sh_wa_prev.
  All six must be computable; ebit+dda>0, cfo>0, equity>0, rev>0, ni>0,
  sh_wa>0. mktcap = price_before(R) * shares (fallback shares_wa).
  total_debt = ltdebt + debtcur (ltdebt NaN -> 0 only if NEVER reported,
  else skip; debtcur NaN -> 0). div NaN -> 0.
- Composite = mean of 6 percentile ranks (cheap = low for 5 ratios;
  shareholder yield ranked reversed). Cheapest 10% (composite <=
  10th pctile, linear interpolation), then top 25 by 6m momentum
  (price_before(R) / last close before R-6mo - 1); <100 scorable -> skip year.
- Execution next trading day; holdings earn from day after exec day;
  cost on exec day = turnover * 5bps; legs = new entries.
- Report: monthly compounding; screen = first 140 mo, holdout = last 35 mo
  (175 mo total, 2012-05->2026-11); Sharpe rf=0 ddof=1 monthly x sqrt(12);
  bear = days SPY daily close >=20% below running peak (peak over full
  2006-01-03->2026-11-12 SPY series); bear Sharpe daily x sqrt(252);
  maxDD on monthly equity curve (peak starts at first month value).
"""
import json, math, pickle
from datetime import date, timedelta
import numpy as np
import pandas as pd

SRC = '_work/2026-11-17-daily-digging'
TOL = 1e-9

# ---------- load inputs (read-only containers) ----------
ANNUAL = pickle.load(open(f'{SRC}/annual_r21.pkl', 'rb'))
panel_raw = pd.read_pickle(f'{SRC}/panel_close.pkl')
spy = pd.read_csv(f'{SRC}/SPY_daily.csv', index_col=0, parse_dates=True)['Adj Close']
SPY_PX = spy.loc['2006-01-03':'2026-11-12']
PANEL = panel_raw.loc['2006-01-03':'2026-11-12'].reindex(SPY_PX.index)
TDAYS = list(SPY_PX.index)  # pandas Timestamps
TDAYS_D = [d.date() for d in TDAYS]
assert TDAYS_D[0] == date(2006, 1, 3) and TDAYS_D[-1] == date(2026, 11, 12), (TDAYS_D[0], TDAYS_D[-1])
print('TDAYS:', len(TDAYS), TDAYS_D[0], '->', TDAYS_D[-1])

# sector map
cons = pd.read_csv(f'{SRC}/sp500_constituents.csv')
def _norm(s):
    return str(s).replace('.', '-').replace('/', '-').upper()
SECTOR = {_norm(r.Symbol): r['GICS Sector'] for _, r in cons.iterrows()}

# price panel as {ticker: {date: close}} with NaN dropped, sorted dates
PANEL_D = {}
for t in PANEL.columns:
    s = PANEL[t].dropna()
    PANEL_D[t] = (np.array([d.date() for d in s.index]),
                  np.array(s.values, dtype=float))

def price_before(t, rdate):
    """Last close strictly before rdate, or None."""
    if t not in PANEL_D:
        return None
    ds, vs = PANEL_D[t]
    i = np.searchsorted(ds, rdate, side='left') - 1
    return float(vs[i]) if i >= 0 else None

def next_td(rdate):
    i = np.searchsorted(np.array(TDAYS_D, dtype='O'), rdate, side='right')
    return TDAYS_D[min(i, len(TDAYS_D) - 1)]

def may_first_td(year):
    for d in TDAYS_D:
        if d.year == year and d.month == 5:
            return d
    raise ValueError(year)

def parse_filed(v):
    try:
        return date.fromisoformat(str(v)[:10])
    except Exception:
        return None

def latest_fy(t, rdate):
    df = ANNUAL.get(t)
    if df is None:
        return None
    best = None
    for fy in df.index:
        f = parse_filed(df.at[fy, 'filed'])
        if f is not None and f < rdate:
            if best is None or fy > best:
                best = int(fy)
    return best

def isnan(v):
    try:
        return v is None or (isinstance(v, float) and math.isnan(v))
    except TypeError:
        return False

def total_debt(t, fy):
    df = ANNUAL[t]
    lt = df.at[fy, 'ltdebt']
    if isnan(lt):
        if df['ltdebt'].notna().sum() == 0:
            lt = 0.0
        else:
            return None
    dc = df.at[fy, 'debtcur']
    return float(lt) + (0.0 if isnan(dc) else float(dc))

def mktcap(t, rdate, fy):
    df = ANNUAL[t]
    sh = df.at[fy, 'shares']
    if isnan(sh) or sh <= 0:
        sh = df.at[fy, 'shares_wa']
    if isnan(sh) or sh <= 0:
        return None
    p = price_before(t, rdate)
    if p is None:
        return None
    return p * float(sh)

def rank_pct(vals):
    """Average rank for ties, 1-based, divided by N (pandas rank(pct=True))."""
    v = np.asarray(vals, dtype=float)
    n = len(v)
    order = np.argsort(v, kind='stable')
    ranks = np.empty(n, dtype=float)
    i = 0
    while i < n:
        j = i
        while j + 1 < n and v[order[j + 1]] == v[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0  # 1-based average rank
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks / n

def quantile_linear(vals, q):
    s = np.sort(np.asarray(vals, dtype=float))
    n = len(s)
    pos = q * (n - 1)
    lo = int(math.floor(pos)); hi = int(math.ceil(pos))
    if lo == hi:
        return float(s[lo])
    return float(s[lo] + (pos - lo) * (s[hi] - s[lo]))

# ---------- strategy ----------
holdings_list = []
cohort = []
for y in range(2009, 2027):
    R = may_first_td(y)
    rows = []  # (ticker, pb, pe, ps, ebitda_ev, pcf, shy, mom6)
    for t, df in ANNUAL.items():
        sec = SECTOR.get(_norm(t))
        if sec in ('Financials', 'Utilities'):
            continue
        fy = latest_fy(t, R)
        if fy is None or (fy - 1) not in df.index:
            continue
        g = lambda c: df.at[fy, c]
        ebit, dda, cash, equity, rev, cfo, ni = g('ebit'), g('dda'), g('cash'), g('equity'), g('rev'), g('cfo'), g('ni')
        sh_wa, sh_wa_prev = g('shares_wa'), df.at[fy - 1, 'shares_wa']
        div = g('div')
        if any(isnan(v) for v in (ebit, dda, cash, equity, rev, cfo, ni, sh_wa, sh_wa_prev)):
            continue
        if float(ebit) + float(dda) <= 0 or float(cfo) <= 0 or float(equity) <= 0 \
                or float(rev) <= 0 or float(ni) <= 0 or float(sh_wa) <= 0:
            continue
        mc = mktcap(t, R, fy)
        td = total_debt(t, fy)
        p = price_before(t, R)
        if mc is None or td is None or p is None:
            continue
        ev = mc + td - float(cash)
        if ev <= 0:
            continue
        eps = float(ni) / float(sh_wa)
        if eps <= 0:
            continue
        pb = mc / float(equity)
        pe = p / eps
        ps = mc / float(rev)
        ebitda_ev = (float(ebit) + float(dda)) / ev
        pcf = mc / float(cfo)
        divy = (0.0 if isnan(div) else float(div)) / mc
        buyback_y = (float(sh_wa_prev) - float(sh_wa)) / float(sh_wa_prev)
        shy = divy + buyback_y
        # 6m momentum: last close before R - 6 calendar months
        r6 = date(R.year if R.month > 6 else R.year - 1, R.month - 6 if R.month > 6 else R.month + 6, 1)
        # careful: R is May 1 -> R-6mo = Nov 1 prior year
        ds, vs = PANEL_D.get(t, (np.array([], dtype='O'), np.array([])))
        i6 = np.searchsorted(ds, r6, side='left') - 1
        if i6 < 0:
            continue
        mom6 = p / float(vs[i6]) - 1
        rows.append((t, pb, pe, ps, ebitda_ev, pcf, shy, mom6))
    if len(rows) < 100:
        print(y, 'too few:', len(rows))
        continue
    arr = {c: np.array([r[i] for r in rows], dtype=float)
           for i, c in enumerate(['t', 'pb', 'pe', 'ps', 'ebitda_ev', 'pcf', 'shy', 'mom6'])
           if c != 't'}
    tickers = [r[0] for r in rows]
    comp = np.mean([rank_pct(arr['pb']), rank_pct(arr['pe']), rank_pct(arr['ps']),
                    rank_pct(arr['ebitda_ev']), rank_pct(arr['pcf']),
                    rank_pct(-arr['shy'])], axis=0)
    thresh = quantile_linear(comp, 0.10)
    cheap_idx = [i for i in range(len(rows)) if comp[i] <= thresh]
    # nlargest by mom6, stable in original order for ties
    cheap_idx.sort(key=lambda i: -arr['mom6'][i])  # python sort is stable
    top_idx = cheap_idx[:min(25, len(cheap_idx))]
    top = sorted(tickers[i] for i in top_idx)
    holdings_list.append((R, top, []))
    cohort.append([y, len(rows), len(cheap_idx), len(top)])
print('rebalances:', len(holdings_list))
print('cohort:', cohort)

# ---------- build_daily ----------
# daily returns per ticker (dict date->ret), computed from PANEL_D
def daily_ret_series(t):
    ds, vs = PANEL_D[t]
    return ds, vs

# precompute daily returns on the TDAYS grid (pandas pct_change semantics:
# return vs previous GRID row; NaN if either row is NaN)
RET = {}
for t, (ds, vs) in PANEL_D.items():
    pos = {d: i for i, d in enumerate(ds)}
    grid = np.full(len(TDAYS_D), np.nan)
    for i, d in enumerate(TDAYS_D):
        if d in pos:
            grid[i] = vs[pos[d]]
    d = {}
    for i in range(1, len(TDAYS_D)):
        if not (math.isnan(grid[i]) or math.isnan(grid[i - 1])):
            d[TDAYS_D[i]] = grid[i] / grid[i - 1] - 1
    RET[t] = d

execs = [(next_td(R), longs, shorts) for R, longs, shorts in holdings_list]
strat = {}  # date -> daily return
cost_day = {}
prev_w = {}
legs = 0
for i, (exec_day, longs, shorts) in enumerate(execs):
    w = {}
    if longs:
        wl = 1.0 / len(longs)
        for t in longs:
            w[t] = wl
    keys = set(prev_w) | set(w)
    for k in keys:
        if abs(prev_w.get(k, 0.0)) < 1e-12 and abs(w.get(k, 0.0)) > 1e-12:
            legs += 1
    turnover = sum(abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) for k in keys)
    cost_day[exec_day] = turnover * 0.0005
    nxt_exec = execs[i + 1][0] if i + 1 < len(execs) else next_td(date(2026, 11, 30))
    days = [d for d in TDAYS_D if exec_day < d <= nxt_exec]
    if days and longs:
        for d in days:
            vals = [RET[t][d] for t in longs if d in RET.get(t, {})]
            strat[d] = float(np.mean(vals)) if vals else float('nan')
    prev_w = w
strat = {d: v for d, v in strat.items() if not (isinstance(v, float) and math.isnan(v))}
for d, c in cost_day.items():
    if d in strat:
        strat[d] -= c
strat_dates = sorted(strat)
print('strat daily n:', len(strat_dates), strat_dates[0], '->', strat_dates[-1])
print('legs:', legs)

# ---------- report ----------
def monthly_rets(daily_dict):
    months = {}
    for d in sorted(daily_dict):
        months.setdefault((d.year, d.month), []).append(daily_dict[d])
    out = []
    for ym in sorted(months):
        p = 1.0
        for r in months[ym]:
            p *= (1 + r)
        out.append((ym, p - 1))
    return out

def sharpe(rs, freq):
    a = np.array(rs, dtype=float)
    a = a[~np.isnan(a)]
    if len(a) < 2 or np.std(a, ddof=1) == 0:
        return None
    return float(np.mean(a) / np.std(a, ddof=1) * math.sqrt(freq))

def cumret(rs):
    p = 1.0
    for r in rs:
        p *= (1 + r)
    return p - 1

def maxdd(rs):
    eq = np.cumprod([1 + r for r in rs])
    return float(np.min(eq / np.maximum.accumulate(eq) - 1))

strat_m = monthly_rets(strat)
# SPY monthly on strat dates
spy_daily = {}
spy_vals = SPY_PX.values
spy_idx = [d.date() for d in SPY_PX.index]
for i in range(1, len(spy_idx)):
    spy_daily[spy_idx[i]] = float(spy_vals[i] / spy_vals[i - 1] - 1)
spy_m_full = monthly_rets({d: v for d, v in spy_daily.items() if d in strat})
common = sorted(set([ym for ym, _ in strat_m]) & set([ym for ym, _ in spy_m_full]))
smap = dict(strat_m); bmap = dict(spy_m_full)
s_m = [smap[ym] for ym in common]; b_m = [bmap[ym] for ym in common]
print('months:', len(s_m), common[0], '->', common[-1])
n = len(s_m); k = int(n * 0.8)
s_scr, s_hold = s_m[:k], s_m[k:]
b_scr, b_hold = b_m[:k], b_m[k:]
out = {
    'id': 'r21-oshaughnessy-trending-value',
    'window': f"{holdings_list[0][0].isoformat()}->2026-11",
    'legs': int(legs),
    'n_native': n,
    'screen': {'n': len(s_scr), 'strat_sharpe': sharpe(s_scr, 12),
               'spy_sharpe': sharpe(b_scr, 12)},
    'holdout': {'n': len(s_hold), 'strat_sharpe': sharpe(s_hold, 12),
                'spy_sharpe': sharpe(b_hold, 12)},
}
out['screen']['gate'] = max(0.6, (out['screen']['spy_sharpe'] or 0) + 0.5)
out['holdout']['gate'] = max(0.6, (out['holdout']['spy_sharpe'] or 0) + 0.5)
out['screen']['pass'] = out['screen']['strat_sharpe'] >= out['screen']['gate']
out['holdout']['pass'] = out['holdout']['strat_sharpe'] >= out['holdout']['gate']
# bear segment: SPY running-peak drawdown <= -20% over full SPY series
spy_close = np.array(spy_vals, dtype=float)
dd = spy_close / np.maximum.accumulate(spy_close) - 1
bear_days = {spy_idx[i] for i in range(len(spy_idx)) if dd[i] <= -0.20}
idx = [d for d in strat_dates if d in bear_days]
s_bear = [strat[d] for d in idx]
b_bear = [spy_daily[d] for d in idx]
out['bear'] = {'n_days': len(idx), 'strat_sharpe': sharpe(s_bear, 252),
               'spy_sharpe': sharpe(b_bear, 252)}
out['bear']['pass'] = out['bear']['strat_sharpe'] >= out['bear']['spy_sharpe']
out['full'] = {'strat_sharpe': sharpe(s_m, 12), 'spy_sharpe': sharpe(b_m, 12),
               'strat_cum': cumret(s_m), 'spy_cum': cumret(b_m),
               'strat_maxdd': maxdd(s_m), 'spy_maxdd': maxdd(b_m)}
out['compliant'] = bool(out['screen']['pass'] and out['holdout']['pass']
                        and out['bear']['pass'] and legs >= 100)
out['blocked'] = bool(legs < 100)
out['cohort'] = cohort
print(json.dumps(out, indent=2))

# ---------- compare ----------
orig = json.load(open(f'{SRC}/results_r21-oshaughnessy-trending-value.json'))
orig_full = json.load(open(f'{SRC}/results_oshaughnessy.json'))
checks = []
def chk(name, a, b):
    ok = (a is None and b is None) or (a is not None and b is not None and abs(a - b) <= TOL)
    checks.append((name, a, b, ok))
    print(('PASS' if ok else 'FAIL'), name, 'recheck=', a, 'published=', b)
chk('legs', out['legs'], orig['legs'])
chk('n_native', out['n_native'], orig['n_native'])
chk('window', 1 if out['window'] == orig['window'] else 0, 1)
chk('screen.n', out['screen']['n'], orig['screen']['n'])
chk('screen.strat_sharpe', out['screen']['strat_sharpe'], orig['screen']['strat_sharpe'])
chk('screen.spy_sharpe', out['screen']['spy_sharpe'], orig['screen']['spy_sharpe'])
chk('screen.gate', out['screen']['gate'], orig['screen']['gate'])
chk('screen.pass', 1 if out['screen']['pass'] == orig['screen']['pass'] else 0, 1)
chk('holdout.n', out['holdout']['n'], orig['holdout']['n'])
chk('holdout.strat_sharpe', out['holdout']['strat_sharpe'], orig['holdout']['strat_sharpe'])
chk('holdout.spy_sharpe', out['holdout']['spy_sharpe'], orig['holdout']['spy_sharpe'])
chk('holdout.gate', out['holdout']['gate'], orig['holdout']['gate'])
chk('holdout.pass', 1 if out['holdout']['pass'] == orig['holdout']['pass'] else 0, 1)
chk('bear.n_days', out['bear']['n_days'], orig['bear']['n_days'])
chk('bear.strat_sharpe', out['bear']['strat_sharpe'], orig['bear']['strat_sharpe'])
chk('bear.spy_sharpe', out['bear']['spy_sharpe'], orig['bear']['spy_sharpe'])
chk('bear.pass', 1 if out['bear']['pass'] == orig['bear']['pass'] else 0, 1)
chk('full.strat_sharpe', out['full']['strat_sharpe'], orig['full']['strat_sharpe'])
chk('full.spy_sharpe', out['full']['spy_sharpe'], orig['full']['spy_sharpe'])
chk('full.strat_cum', out['full']['strat_cum'], orig['full']['strat_cum'])
chk('full.spy_cum', out['full']['spy_cum'], orig['full']['spy_cum'])
chk('full.strat_maxdd', out['full']['strat_maxdd'], orig['full']['strat_maxdd'])
chk('full.spy_maxdd', out['full']['spy_maxdd'], orig['full']['spy_maxdd'])
chk('compliant', 1 if out['compliant'] == orig['compliant'] else 0, 1)
chk('blocked', 1 if out['blocked'] == orig['blocked'] else 0, 1)
chk('cohort', 1 if out['cohort'] == orig_full['cohort'] else 0, 1)
npass = sum(1 for c in checks if c[3])
print(f'RECHECK: {npass}/{len(checks)} match (tol {TOL})')
json.dump({'out': out, 'checks': [{'name': c[0], 'recheck': c[1], 'published': c[2], 'ok': c[3]} for c in checks],
           'npass': npass, 'ntotal': len(checks)},
          open('_work/2026-11-30-daily-digging/recheck_r21_oshaughnessy.json', 'w'), indent=2)
