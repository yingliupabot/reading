"""Exploratory backtest E1 — r29-polymarket-recession-regime.
Stdlib only. Spec frozen in PRE_REGISTER.md (2026-11-25).
Rule: month-end P (Polymarket 'US recession in 2025?' YES price) >= THRESH
  -> 100% TLT next month, else 100% SPY. Cost 5bps on switch days.
Window 2025-01-02 -> 2025-12-31. EXPLORATORY: ~1y, ~12 decisions, no bear
segment (max close DD -18.8%). Not a compliance test.
"""
import json, math, statistics
from datetime import datetime, date, timezone

D = '_work/2026-11-25-daily-digging/'

def load_yahoo(path):
    d = json.load(open(path))
    r = d['chart']['result'][0]
    ts = r['timestamp']
    px = r['indicators']['adjclose'][0]['adjclose']
    out = []
    for t, p in zip(ts, px):
        assert p is not None
        out.append((datetime.fromtimestamp(t, tz=timezone.utc).date(), p))
    out.sort()
    return out

def pct_changes(levels):
    return [(d1, p1 / p0 - 1.0) for (d0, p0), (d1, p1) in zip(levels, levels[1:])]

spy_levels = load_yahoo(D + 'spy_2025.json')
tlt_levels = load_yahoo(D + 'tlt_2025.json')
assert [d for d, _ in spy_levels] == [d for d, _ in tlt_levels], 'date mismatch'
spy_d = dict(pct_changes(spy_levels))
tlt_d = dict(pct_changes(tlt_levels))
days = sorted(spy_d)  # return dates; first = 2024-12-03
win = [d for d in days if date(2025, 1, 2) <= d <= date(2025, 12, 31)]
assert len(win) == 250, len(win)

# --- P series: last point at/before 23:59:59 UTC of a date ---
hist = json.load(open(D + 'probe/hist_rec25_yes.json'))['history']
pts = sorted((datetime.fromtimestamp(h['t'], tz=timezone.utc), h['p']) for h in hist)
assert len(pts) == 716 and pts[0][1] == 0.195 and pts[-1][1] == 0.0015

def p_daily(dt):
    end = datetime(dt.year, dt.month, dt.day, 23, 59, 59, tzinfo=timezone.utc)
    cands = [p for t, p in pts if t <= end]
    return cands[-1] if cands else None

def sharpe(rets, freq):
    if len(rets) < 2:
        return None
    sd = statistics.stdev(rets)
    return statistics.mean(rets) / sd * math.sqrt(freq) if sd else None

def cumret(rets):
    p = 1.0
    for r in rets:
        p *= (1 + r)
    return p - 1

def maxdd(rets):
    eq = peak = 1.0
    worst = 0.0
    for r in rets:
        eq *= (1 + r)
        peak = max(peak, eq)
        worst = min(worst, eq / peak - 1)
    return worst

def monthly(rets_by_day):
    months = {}
    for d, r in rets_by_day:
        months.setdefault((d.year, d.month), []).append(r)
    out = []
    for ym in sorted(months):
        p = 1.0
        for r in months[ym]:
            p *= (1 + r)
        out.append(p - 1)
    return out

# month-ends (last trading day of each month in window)
month_ends = []
seen = set()
for d in win:
    ym = (d.year, d.month)
    if ym not in seen:
        seen.add(ym)
    month_ends.append(d)
month_ends = sorted({(d.year, d.month): d for d in win}.values())
assert len(month_ends) == 12

def run(thresh):
    # decisions at Jan..Nov month-ends; position for following month
    decisions = []  # (decision_date, P, position_for_next_month)
    pos = 'SPY'
    pos_by_day = {}
    switches = 0
    switch_days = []
    # walk trading days in order; at each month-end (except Dec) decide
    for i, d in enumerate(win):
        # position for day d is current pos (set by earlier decisions)
        pos_by_day[d] = pos
        if d in month_ends and d.month != 12:
            p = p_daily(d)
            newpos = 'TLT' if (p is not None and p >= thresh) else 'SPY'
            decisions.append((str(d), None if p is None else round(p, 4), newpos))
            if newpos != pos:
                switches += 1
                # trade at this close; cost lands on first day of new position
                nxt = win[i + 1]
                switch_days.append(nxt)
                pos = newpos
    strat = []
    for d in win:
        r = spy_d[d] if pos_by_day[d] == 'SPY' else tlt_d[d]
        if d in switch_days:
            r -= 0.0005
        strat.append((d, r))
    spy_rets = [spy_d[d] for d in win]
    tlt_rets = [tlt_d[d] for d in win]
    s_rets = [r for _, r in strat]
    # April drawdown: equity from 2025-03-31 close to 2025-04-30 close
    def dd_in_range(rets_by_day, d0, d1):
        eq = 1.0
        peak = 1.0
        worst = 0.0
        for d, r in rets_by_day:
            if d0 <= d <= d1:
                eq *= (1 + r)
                peak = max(peak, eq)
                worst = min(worst, eq / peak - 1)
        return worst
    apr_s = dd_in_range(strat, date(2025, 4, 1), date(2025, 4, 30))
    apr_spy = dd_in_range([(d, spy_d[d]) for d in win], date(2025, 4, 1), date(2025, 4, 30))
    months_in_tlt = sum(1 for d in win if pos_by_day[d] == 'TLT')
    return {
        'threshold': thresh,
        'decisions': decisions,
        'switches': switches,
        'months_in_TLT_trading_days': months_in_tlt,
        'strat_sharpe_daily': sharpe(s_rets, 252),
        'spy_sharpe_daily': sharpe(spy_rets, 252),
        'tlt_sharpe_daily': sharpe(tlt_rets, 252),
        'strat_sharpe_monthly': sharpe(monthly(strat), 12),
        'spy_sharpe_monthly': sharpe(monthly([(d, spy_d[d]) for d in win]), 12),
        'strat_cum': cumret(s_rets),
        'spy_cum': cumret(spy_rets),
        'tlt_cum': cumret(tlt_rets),
        'strat_maxdd': maxdd(s_rets),
        'spy_maxdd': maxdd(spy_rets),
        'april_maxdd_strat': apr_s,
        'april_maxdd_spy': apr_spy,
        'n_days': len(win),
    }

out = {}
for th in (0.30, 0.25, 0.50):
    out[str(th)] = run(th)
    r = out[str(th)]
    print(f"== threshold {th}: switches={r['switches']} TLT days={r['months_in_TLT_trading_days']}")
    print(f"   decisions (month-end, P, next-month pos): {r['decisions']}")
    print(f"   daily Sharpe strat {r['strat_sharpe_daily']:.3f} / SPY {r['spy_sharpe_daily']:.3f} / TLT {r['tlt_sharpe_daily']:.3f}")
    print(f"   monthly Sharpe strat {r['strat_sharpe_monthly']:.3f} / SPY {r['spy_sharpe_monthly']:.3f}")
    print(f"   cum strat {r['strat_cum']*100:.1f}% / SPY {r['spy_cum']*100:.1f}% / TLT {r['tlt_cum']*100:.1f}%")
    print(f"   maxDD strat {r['strat_maxdd']*100:.1f}% / SPY {r['spy_maxdd']*100:.1f}%")
    print(f"   April maxDD strat {r['april_maxdd_strat']*100:.1f}% / SPY {r['april_maxdd_spy']*100:.1f}%")
json.dump(out, open(D + 'results_e1_polymarket.json', 'w'), indent=1)
print('window SPY close maxDD check:', end=' ')
eq = peak = 1.0
worst = 0.0
for d in win:
    eq *= (1 + spy_d[d])
    peak = max(peak, eq)
    worst = min(worst, eq / peak - 1)
print(f"{worst*100:.1f}% (bear segment needs <= -20%: {'YES' if worst <= -0.20 else 'NO'})")
