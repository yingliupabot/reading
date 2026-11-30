"""Rescue for r25-aegis (PRE_REGISTER §4): equal-weight basket variant.
Same annual baskets (aegis_baskets.json), same execution/cost mechanics,
but NO SLSQP — equal weight 1/N on the basket each month.
Tests whether the Sortino optimizer adds or destroys value vs the basket itself.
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
baskets = {int(k): v for k, v in json.load(open('aegis_baskets.json')).items()}

strat_daily = pd.Series(index=CAL, dtype=float)
cost_day = {}
prev_w = None
legs = 0
hold_list = []
for e in me:
    if e < pd.Timestamp('2007-12-31') or e > pd.Timestamp('2026-09-30'):
        continue
    year = (e + pd.offsets.MonthBegin(1)).year
    basket = baskets.get(year - 1, [])
    if basket:
        hold_list.append((e, basket))
for k, (e, basket) in enumerate(hold_list):
    n = len(basket)
    w = pd.Series(0.0, index=px.columns)
    w.loc[basket] = 1.0 / n
    nxt_month = e + pd.offsets.MonthBegin(1)
    exec_day = CAL[CAL >= nxt_month][0]
    if k + 1 < len(hold_list):
        nxt_month2 = hold_list[k + 1][0] + pd.offsets.MonthBegin(1)
        nxt_exec = CAL[CAL >= nxt_month2][0]
    else:
        nxt_exec = pd.Timestamp('2026-10-31')
    days = CAL[(CAL > exec_day) & (CAL <= nxt_exec)]
    legs += int((w != 0).sum())
    turnover = float((w - prev_w).abs().sum()) if prev_w is not None else float(w.abs().sum())
    if turnover > 0:
        cost_day[exec_day] = turnover * 0.0005
    r = (ret.loc[days].fillna(0.0) * w).sum(axis=1)
    strat_daily.loc[days] = r
    prev_w = w
strat_daily = strat_daily.dropna()
for d, cst in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= cst
strat_m = monthly_returns(strat_daily)
print('monthly n:', len(strat_m), strat_m.index[0], '->', strat_m.index[-1], '| legs:', legs)
spy = load_adj('SPY')
spy_m = monthly_returns(spy.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
out = report('r25-aegis-equalweight-rescue', strat_daily, strat_m, 12, spy, spy_m,
             legs, '2008-01->2026-10')
json.dump(out, open('results_r25-aegis-equalweight-rescue.json', 'w'), indent=1)
for sec in ('screen', 'holdout', 'bear', 'full'):
    print(sec, {kk: fmt(vv) for kk, vv in out[sec].items()})
print('compliant:', out['compliant'])
# annual returns for cross-check vs paper Table II
ann = strat_m.groupby(strat_m.index.year).apply(lambda x: (1 + x).prod() - 1)
print('annual net returns:'); print(ann.round(3).to_string())
