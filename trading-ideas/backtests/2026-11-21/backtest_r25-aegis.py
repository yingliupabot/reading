"""r25-aegis — AEGIS (arXiv:2604.09060) (PRE_REGISTER §3f).
Annual basket selection (Dec month-end, 12-1m formation, VAM anchors + greedy
minimax-correlation diversifiers to N=50) + monthly SLSQP Sortino weights
(trailing 3m daily returns, Rf=4%, sum w=1, 0<=w<=0.05).
Universe: S&P 500 panel ∩ Wikipedia current S&P 500 list (GICS sectors).
Execution/monthly mechanics mirror r24-hqm-top50. Cost 0.0005*sum|dw|.
Holdings 2008-01 -> 2026-10 (238 months). legs = 50 x months.
Contingencies (paper silent): basket <20 stocks -> cap = max(0.05, 1/N);
SLSQP failure -> equal weights (logged).
"""
import pandas as pd, numpy as np, json, sys, time
sys.path.insert(0, '.')
from lib import report, monthly_returns, fmt
from r23_common import load_adj, CAL, month_ends
from scipy.optimize import minimize

t0 = time.time()
panel = pd.read_pickle('panel_close.pkl')
px = panel.reindex(CAL)
# GICS sectors from Wikipedia current S&P 500 list (fetched 2026-11-21)
wiki = pd.read_html('/tmp/sp500wiki.html')[0]
sector = dict(zip(wiki['Symbol'].str.strip(), wiki['GICS Sector'].str.strip()))
universe = [t for t in px.columns if t in sector]
print('universe (panel ∩ wiki):', len(universe), 'of panel', len(px.columns))
json.dump(sector, open('sp500_gics_sectors.json', 'w'), indent=1)
pxu = px[universe]
ret = pxu.pct_change(fill_method=None)
logret = np.log(pxu / pxu.shift(1))
me = month_ends()
me = me[me <= pd.Timestamp('2026-10-30')]
me_close = pxu.loc[me]
me_close.index = me_close.index.to_period('M')
hist = pxu.notna().cumsum()

def select_basket(sel_date):
    """sel_date: December month-end (Period M). Formation: 12-1m ending November.
    Returns list of tickers (anchors + diversifiers, <=50)."""
    p_nov = sel_date.to_period('M') - 1  # November
    p_nov_prev = p_nov - 12
    R = me_close.loc[p_nov] / me_close.loc[p_nov_prev] - 1
    # daily log returns over the 12m window (Dec prev year .. Nov), for sigma/corr
    # window = daily closes strictly after Nov prev-year month-end through Nov month-end
    nov_prev_date = me[me.to_period('M') == p_nov_prev][0]
    nov_date = me[me.to_period('M') == p_nov][0]
    win = CAL[(CAL > nov_prev_date) & (CAL <= nov_date)]
    lr = logret.loc[win]
    valid = lr.notna().sum() >= 200
    sig = lr.std(ddof=1) * np.sqrt(252)
    elig = (hist.loc[sel_date] >= 252) & R.notna() & valid & sig.notna() & (sig > 0)
    R_e = R[elig]
    sig_e = sig[elig]
    if len(R_e) < 10:
        return [], {}
    # sector leaders by R, VAM-scored, top 3 anchors
    sectors = {}
    for t in R_e.index:
        sectors.setdefault(sector[t], []).append(t)
    leaders = []
    for s, members in sectors.items():
        best = R_e[members].idxmax()
        leaders.append((best, float(R_e[best] / sig_e[best])))
    leaders.sort(key=lambda x: -x[1])
    anchors = [t for t, _ in leaders[:3]]
    # diversifier pool: R > 0, not anchors
    pool = [t for t in R_e.index if t not in anchors and R_e[t] > 0]
    # correlation matrix on the window (daily log returns)
    corr = lr[pool + anchors].corr().fillna(0.0)
    basket = list(anchors)
    remaining = set(pool)
    while len(basket) < 50 and remaining:
        best_c, best_rho = None, np.inf
        for c in remaining:
            rho = float(np.abs(corr.loc[c, basket]).max())
            if rho < best_rho:
                best_rho, best_c = rho, c
        if best_c is None:
            break
        basket.append(best_c)
        remaining.discard(best_c)
    return basket, {'n_eligible': int(len(R_e)), 'n_pool': len(pool),
                    'anchors': anchors, 'n_sectors': len(sectors)}

# ---- annual selections ----
selections = {}   # year -> basket
sel_info = {}
for y in range(2007, 2026):
    sel_date = me[(me.year == y) & (me.month == 12)][0]
    basket, info = select_basket(sel_date)
    selections[y] = basket
    sel_info[y] = info
    print(f'selection Dec {y}: basket {len(basket)} | eligible {info.get("n_eligible")} '
          f'| pool {info.get("n_pool")} | anchors {info.get("anchors")}',
          flush=True)
json.dump({str(k): v for k, v in selections.items()},
          open('aegis_baskets.json', 'w'), indent=1)

# ---- monthly SLSQP weights + daily returns (HQM convention) ----
def sortino_objective(R_daily):
    """R_daily: (T, N) simple daily returns. Returns objective(w) = -Sortino."""
    rf_d = 0.04 / 252
    def obj(w):
        pr = R_daily @ w
        ann_ret = pr.mean() * 252
        downside = np.minimum(pr - rf_d, 0.0)
        lpm = np.sqrt(np.mean(downside ** 2)) * np.sqrt(252)
        return -(ann_ret - 0.04) / (lpm + 1e-8)
    return obj

strat_daily = pd.Series(index=CAL, dtype=float)
cost_day = {}
prev_w = None
prev_basket = None
legs = 0
slsqp_fail = 0
cap_relaxed = 0
hold_months = []
# Holding periods, mirroring HQM: signal list ends Sep 2026, last holding ends 2026-10-31.
hold_list = []
for e in me:
    if e < pd.Timestamp('2007-12-31') or e > pd.Timestamp('2026-09-30'):
        continue
    year = (e + pd.offsets.MonthBegin(1)).year
    basket = selections.get(year - 1, [])
    if basket:
        hold_list.append((e, basket))
for k, (e, basket) in enumerate(hold_list):
    # training window: trailing 3 months of daily closes ending at e
    train_start = e - pd.offsets.DateOffset(months=3)
    train_days = CAL[(CAL > train_start) & (CAL <= e)]
    Rtr = ret.loc[train_days, basket].fillna(0.0).values
    n = len(basket)
    cap = 0.05 if n >= 20 else max(0.05, 1.0 / n)
    if n < 20:
        cap_relaxed += 1
    obj = sortino_objective(Rtr)
    w0 = np.full(n, 1.0 / n)
    cons = [{'type': 'eq', 'fun': lambda w: np.sum(w) - 1.0}]
    res = minimize(obj, w0, method='SLSQP', bounds=[(0.0, cap)] * n,
                   constraints=cons, options={'maxiter': 500, 'ftol': 1e-9})
    if not res.success:
        slsqp_fail += 1
        w_opt = w0
    else:
        w_opt = np.clip(res.x, 0, None)
        w_opt = w_opt / w_opt.sum()
    w = pd.Series(0.0, index=pxu.columns)
    w.loc[basket] = w_opt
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
    prev_basket = basket
    hold_months.append(str(e.date()))
strat_daily = strat_daily.dropna()
for d, cst in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= cst
print('hold months:', len(hold_months), hold_months[0], '->', hold_months[-1])
print('legs:', legs, '| SLSQP failures (fell back to equal weight):', slsqp_fail,
      '| cap-relaxed months:', cap_relaxed, '| elapsed min:', round((time.time() - t0) / 60, 1))

strat_m = monthly_returns(strat_daily)
print('monthly n:', len(strat_m), strat_m.index[0], '->', strat_m.index[-1])
spy = load_adj('SPY')
spy_m = monthly_returns(spy.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
out = report('r25-aegis', strat_daily, strat_m, 12, spy, spy_m, legs, '2008-01->2026-10')
out['n_hold_months'] = len(hold_months)
out['slsqp_failures'] = slsqp_fail
out['cap_relaxed_months'] = cap_relaxed
out['basket_sizes'] = {str(y): len(b) for y, b in selections.items()}
json.dump(out, open('results_r25-aegis.json', 'w'), indent=1)
for sec in ('screen', 'holdout', 'bear', 'full'):
    print(sec, {kk: fmt(vv) for kk, vv in out[sec].items()})
print('compliant:', out['compliant'], 'blocked:', out['blocked'])
