"""Rescue for r25-dynamic-momentum (PRE_REGISTER §4): Cooper-Gutierrez-Hameed
market-state filter — hold the base WML only in bull states (past 12m SPY total
return > 0 at formation month-end), else cash. Same WML, execution, costs and
windows as §3d. Reports full gates for the filtered series.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
from lib import report, monthly_returns, fmt
from r23_common import load_adj, CAL, month_ends

panel = pd.read_pickle('panel_close.pkl')
px = panel.reindex(CAL)
ret = px.pct_change(fill_method=None)
me = month_ends()
me = me[me <= pd.Timestamp('2026-10-30')]
me_close = px.loc[me]
me_close.index = me_close.index.to_period('M')
hist = px.notna().cumsum()

signals = []
for e in me:
    if e < pd.Timestamp('2007-02-28') or e > pd.Timestamp('2026-09-30'):
        continue
    p = e.to_period('M')
    h = hist.loc[e]
    eligible = (h >= 252)
    r121 = me_close.loc[p - 1] / me_close.loc[p - 13] - 1
    df = pd.DataFrame({'r121': r121})
    df = df[eligible & df.notna().all(axis=1)]
    ranks = df['r121'].rank(pct=True)
    n = len(df)
    n10 = max(1, int(round(n * 0.1)))
    longs = ranks.nlargest(n10).index.tolist()
    shorts = ranks.nsmallest(n10).index.tolist()
    w = pd.Series(0.0, index=px.columns)
    w.loc[longs] = 1.0 / len(longs)
    w.loc[shorts] = -1.0 / len(shorts)
    signals.append((e, w))

wml_daily_gross = pd.Series(index=CAL, dtype=float)
cost_day = {}
prev_w = None
exec_days = []
for k, (e, w) in enumerate(signals):
    nxt_month = e + pd.offsets.MonthBegin(1)
    exec_day = CAL[CAL >= nxt_month][0]
    exec_days.append(exec_day)
    nxt_exec = pd.Timestamp('2026-10-31')
    if k + 1 < len(signals):
        nxt_month2 = signals[k + 1][0] + pd.offsets.MonthBegin(1)
        nxt_exec = CAL[CAL >= nxt_month2][0]
    days = CAL[(CAL > exec_day) & (CAL <= nxt_exec)]
    turnover = float((w - prev_w).abs().sum()) if prev_w is not None else float(w.abs().sum())
    if turnover > 0:
        cost_day[exec_day] = turnover * 0.0005
    r = (ret.loc[days].fillna(0.0) * w).sum(axis=1)
    wml_daily_gross.loc[days] = r
    prev_w = w
wml_daily_gross = wml_daily_gross.dropna()
wml_daily_net = wml_daily_gross.copy()
for d, cst in cost_day.items():
    if d in wml_daily_net.index:
        wml_daily_net.loc[d] -= cst
wml_m = monthly_returns(wml_daily_net)
assert len(wml_m) == 236

# CGH state: bull if past 12m SPY total return > 0 at formation month-end
spy_ext = pd.read_csv('SPY_daily_extended.csv', index_col=0, parse_dates=True)['Adj Close']
me_ext = month_ends(spy_ext.index)
me_spy = spy_ext.loc[me_ext]
me_spy.index = me_spy.index.to_period('M')
bull = []
for e in [s[0] for s in signals]:
    p = e.to_period('M')
    r12 = me_spy.loc[p] / me_spy.loc[p - 12] - 1
    bull.append(1.0 if r12 > 0 else 0.0)
bull = np.array(bull)
print('bull-state holding months:', int(bull.sum()), 'of', len(bull))

# Filtered monthly series: WML return in bull months, 0 in bear months.
# Cash months earn 0 (no T-bill credit per catalog Sharpe rf=0 convention).
cgh_m = wml_m.values * bull
cgh_m = pd.Series(cgh_m, index=wml_m.index)
# Daily series for bear segment: spread monthly return uniformly over the month's days
# (r20 §2 convention) — build from wml daily net, zeroing bear-state holding months.
# Map each calendar day to its holding month's bull flag via exec days.
cgh_daily = wml_daily_net.copy()
for kk, (e, w) in enumerate(signals):
    exec_day = exec_days[kk]
    nxt_exec = exec_days[kk + 1] if kk + 1 < len(signals) else pd.Timestamp('2026-10-31')
    if kk + 1 < len(signals):
        nxt_month2 = signals[kk + 1][0] + pd.offsets.MonthBegin(1)
        nxt_exec = CAL[CAL >= nxt_month2][0]
    days = CAL[(CAL > exec_day) & (CAL <= nxt_exec)]
    if bull[kk] == 0.0:
        cgh_daily.loc[days] = 0.0
cgh_daily = cgh_daily.dropna()
# NOTE: cgh_m (calendar-month) and cgh_daily must be consistent: recompute monthly from daily
cgh_m2 = monthly_returns(cgh_daily)
common = cgh_m2.index.intersection(wml_m.index)
print('cgh monthly n:', len(cgh_m2), '| common with wml_m:', len(common))

spy = load_adj('SPY')
spy_m = monthly_returns(spy.pct_change().loc[wml_daily_net.index])
spy_m = spy_m.loc[common]
legs = int(sum(int((w != 0).sum()) for _, w in signals))
out = report('r25-dynamic-momentum-cgh-rescue', cgh_daily, cgh_m2.loc[common], 12,
             spy, spy_m, legs, '2007-03->2026-10')
out['bull_months'] = int(bull.sum())
json.dump(out, open('results_r25-dynamic-momentum-cgh-rescue.json', 'w'), indent=1)
for sec in ('screen', 'holdout', 'bear', 'full'):
    print(sec, {kk: fmt(vv) for kk, vv in out[sec].items()})
print('compliant:', out['compliant'])
