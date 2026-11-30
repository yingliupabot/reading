"""r20-vaa-g12 — Vigilant Asset Allocation G12 (Keller & Keuning 2017, T5B4).
Spec: PRE_REGISTER.md §3b. Monthly 13612W score; breadth b<4 -> top5 offensive equal
weight; b>=4 -> 100% best defensive. Exec first trading day of next month (close).
Daily series built from constituent daily returns (edgar_common pattern); monthly
series = calendar-month resample (library convention, r17-r19).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
from lib import load_daily, report, monthly_returns

OFF = ['SPY', 'QQQ', 'IWM', 'VGK', 'EWJ', 'EEM', 'IYR', 'GSG', 'GLD', 'HYG', 'LQD', 'TLT']
DEF = ['SHY', 'IEF', 'LQD']
ALL = list(dict.fromkeys(OFF + DEF))

px = {t: load_daily(t) for t in ALL}
cal = px['SPY'].index
dret = {t: px[t].pct_change() for t in ALL}

# month-end closes
me = {t: px[t].resample('M').last() for t in ALL}
mret = {t: me[t].pct_change() for t in ALL}

def score13612(t, mend):
    """13612W at month-end `mend` (Timestamp month-end)."""
    r = mret[t]
    def cum(n):
        # compounded return over last n months ending at mend
        idx = r.index.get_loc(mend)
        window = r.iloc[idx - n + 1: idx + 1]
        if len(window) < n or window.isna().any():
            return np.nan
        return float((1 + window).prod() - 1)
    r1, r3, r6, r12 = cum(1), cum(3), cum(6), cum(12)
    if any(pd.isna(x) for x in (r1, r3, r6, r12)):
        return np.nan
    return 12 * r1 + 4 * r3 + 2 * r6 + 1 * r12

# decision month-ends: 2008-04 .. 2026-09 (holding months 2008-05 .. 2026-10)
decisions = pd.period_range('2008-04', '2026-09', freq='M')
holdings = []  # (exec_day, {ticker: weight})
for p in decisions:
    mend = p.to_timestamp('M')
    sc = {t: score13612(t, mend) for t in ALL}
    assert not any(pd.isna(sc[t]) for t in ALL), (p, {t: sc[t] for t in ALL if pd.isna(sc[t])})
    b = sum(1 for t in OFF if sc[t] <= 0)
    if b < 4:
        top5 = sorted(OFF, key=lambda t: -sc[t])[:5]
        w = {t: 0.2 for t in top5}
    else:
        best = max(DEF, key=lambda t: sc[t])
        w = {best: 1.0}
    # exec day: first trading day of next month
    nxt = (p + 1).to_timestamp()
    exec_day = cal[cal >= nxt][0]
    holdings.append((exec_day, w, b))

strat_daily = pd.Series(index=cal, dtype=float)
legs = 0
prev_w = {}
cost_day = {}
for i, (exec_day, w, b) in enumerate(holdings):
    for k in set(prev_w) | set(w):
        if abs(prev_w.get(k, 0.0)) < 1e-12 and abs(w.get(k, 0.0)) > 1e-12:
            legs += 1
    turnover = sum(abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) for k in set(prev_w) | set(w))
    cost_day[exec_day] = turnover * 0.0005
    nxt_exec = (holdings[i + 1][0] if i + 1 < len(holdings)
                else cal[cal >= pd.Timestamp('2026-11-01')][0])  # first trading day Nov 2026
    days = cal[(cal > exec_day) & (cal <= nxt_exec)]
    if len(days):
        r = pd.DataFrame({t: dret[t].loc[days] for t in w})
        strat_daily.loc[days] = (r * pd.Series(w)).sum(axis=1, skipna=False)
    prev_w = w
strat_daily = strat_daily.dropna()
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c

print('holdings:', len(holdings), '| legs:', legs)
print('strat daily:', len(strat_daily), strat_daily.index.min().date(), '->', strat_daily.index.max().date())
strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(load_daily('SPY').pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
# window ends 2026-10: drop the partial Nov-2026 month (1-2 days, exec-day spillover)
strat_m = strat_m.loc[:'2026-10-31']
spy_m = spy_m.loc[:'2026-10-31']
print('months:', len(strat_m), strat_m.index.min().date(), '->', strat_m.index.max().date())
out = report('r20-vaa-g12', strat_daily, strat_m, 12, load_daily('SPY'), spy_m, legs,
             '2008-05->2026-10')
out['breadth_defensive_months'] = int(sum(1 for _, _, b in holdings if b >= 4))
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open('results_vaa_g12.json', 'w'), indent=2, ensure_ascii=False)
