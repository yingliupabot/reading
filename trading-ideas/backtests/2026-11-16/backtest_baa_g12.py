"""r20-baa-g12 — Bold Asset Allocation (Keller 2022; Quantus).
Spec: PRE_REGISTER.md §3j. Canary = 13612W of SPY/VWO/VEA/BND; any <=0 -> defensive.
Offensive: 12 candidates ranked by price / 13-month-end average, top 6 equal weight.
Defensive: 7 candidates ranked by 12m total return, top 3 equal weight; a defensive
pick with price <= its 13-month-end average is replaced by BIL.
Monthly, exec first trading day of next month (close). Window 2008-09 -> 2026-10.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
from lib import load_daily, report, monthly_returns

CANARY = ['SPY', 'VWO', 'VEA', 'BND']
OFF = ['SPY', 'QQQ', 'IWM', 'VGK', 'EWJ', 'VWO', 'VNQ', 'DBC', 'GLD', 'TLT', 'HYG', 'LQD']
DEF = ['TIP', 'DBC', 'TLT', 'HYG', 'LQD', 'IEF', 'BND']
ALL = list(dict.fromkeys(CANARY + OFF + DEF + ['BIL']))

px = {t: load_daily(t) for t in ALL}
cal = px['SPY'].index
dret = {t: px[t].pct_change() for t in ALL}
me = {t: px[t].resample('M').last() for t in ALL}
mret = {t: me[t].pct_change() for t in ALL}

def cum_ret(t, mend, n):
    r = mret[t]
    idx = r.index.get_loc(mend)
    w = r.iloc[idx - n + 1: idx + 1]
    if len(w) < n or w.isna().any():
        return np.nan
    return float((1 + w).prod() - 1)

def score13612(t, mend):
    r1, r3, r6, r12 = (cum_ret(t, mend, k) for k in (1, 3, 6, 12))
    if any(pd.isna(x) for x in (r1, r3, r6, r12)):
        return np.nan
    return 12 * r1 + 4 * r3 + 2 * r6 + 1 * r12

def avg13(t, mend):
    """Mean of the last 13 month-end closes ending at mend (incl. mend)."""
    s = me[t]
    idx = s.index.get_loc(mend)
    w = s.iloc[idx - 12: idx + 1]
    if len(w) < 13 or w.isna().any():
        return np.nan
    return float(w.mean())

decisions = pd.period_range('2008-08', '2026-09', freq='M')
holdings = []
for p in decisions:
    mend = p.to_timestamp('M')
    can = {t: score13612(t, mend) for t in CANARY}
    assert not any(pd.isna(v) for v in can.values()), (p, can)
    defensive = any(v <= 0 for v in can.values())
    if not defensive:
        rank = {}
        for t in OFF:
            a = avg13(t, mend)
            assert not pd.isna(a), (p, t)
            rank[t] = me[t].loc[mend] / a
        top6 = sorted(OFF, key=lambda t: -rank[t])[:6]
        w = {t: 1.0 / 6 for t in top6}
    else:
        r12 = {t: cum_ret(t, mend, 12) for t in DEF}
        assert not any(pd.isna(v) for v in r12.values()), (p, r12)
        top3 = sorted(DEF, key=lambda t: -r12[t])[:3]
        w = {}
        for t in top3:
            a = avg13(t, mend)
            if me[t].loc[mend] <= a:
                w['BIL'] = w.get('BIL', 0) + 1.0 / 3
            else:
                w[t] = w.get(t, 0) + 1.0 / 3
    nxt = (p + 1).to_timestamp()
    exec_day = cal[cal >= nxt][0]
    holdings.append((exec_day, w, defensive))

strat_daily = pd.Series(index=cal, dtype=float)
legs = 0
prev_w = {}
cost_day = {}
for i, (exec_day, w, defensive) in enumerate(holdings):
    for k in set(prev_w) | set(w):
        if abs(prev_w.get(k, 0.0)) < 1e-12 and abs(w.get(k, 0.0)) > 1e-12:
            legs += 1
    turnover = sum(abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) for k in set(prev_w) | set(w))
    cost_day[exec_day] = turnover * 0.0005
    nxt_exec = (holdings[i + 1][0] if i + 1 < len(holdings)
                else cal[cal >= pd.Timestamp('2026-11-01')][0])
    days = cal[(cal > exec_day) & (cal <= nxt_exec)]
    if len(days):
        r = pd.DataFrame({t: dret[t].loc[days] for t in w})
        strat_daily.loc[days] = (r * pd.Series(w)).sum(axis=1, skipna=False)
    prev_w = w
strat_daily = strat_daily.dropna()
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c

print('holdings:', len(holdings), '| legs:', legs,
      '| defensive months:', int(sum(1 for _, _, df in holdings if df)))
print('strat daily:', len(strat_daily), strat_daily.index.min().date(), '->', strat_daily.index.max().date())
strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(load_daily('SPY').pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
strat_m = strat_m.loc[:'2026-10-31']
spy_m = spy_m.loc[:'2026-10-31']
print('months:', len(strat_m), strat_m.index.min().date(), '->', strat_m.index.max().date())
out = report('r20-baa-g12', strat_daily, strat_m, 12, load_daily('SPY'), spy_m, legs,
             '2008-09->2026-10')
out['defensive_months'] = int(sum(1 for _, _, df in holdings if df))
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open('results_baa_g12.json', 'w'), indent=2, ensure_ascii=False)
