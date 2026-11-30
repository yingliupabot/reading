"""r25-dynamic-momentum — Daniel & Moskowitz (2016) dynamic momentum (PRE_REGISTER §3d).
Base WML: monthly, S&P 500 panel, 12-1m decile long/short, equal weight.
Dynamic weight w_t = mu_hat/(2*lambda*sigma2_WML), mu_hat from published Table 5
col 4 (gamma0=1.973%/mo, gamma_int=-0.397%/mo), sigma2_WML from GJR-GARCH(1,1)
fitted on the SCREENING segment only (scipy MLE, manual implementation).
lambda calibrated on screening so dynamic vol = WML vol.
Diagnostics: static WML, cvol (paper), Gupta 12%-target variant.
Execution/monthly mechanics mirror r24-hqm-top50 (exec = first trading day of
next month close; holding days (exec, next_exec]; cost = turnover*5bps).
Market variance sigma2_m uses raw SPY daily returns (Rf ~0.01%/day is immaterial
vs market daily variance ~1e-4; paper says excess returns).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
from lib import report, monthly_returns, sharpe, fmt
from r23_common import load_adj, CAL, month_ends
from scipy.optimize import minimize

panel = pd.read_pickle('panel_close.pkl')
px = panel.reindex(CAL)
ret = px.pct_change(fill_method=None)
me = month_ends()
me = me[me <= pd.Timestamp('2026-10-30')]
me_close = px.loc[me]
me_close.index = me_close.index.to_period('M')
hist = px.notna().cumsum()

# ---- base WML signals: formation month-end Feb 2007 .. Sep 2026 ----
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
    if len(df) < 100:
        print('WARN few eligible', e.date(), len(df))
        continue
    ranks = df['r121'].rank(pct=True)
    n = len(df)
    n10 = max(1, int(round(n * 0.1)))
    longs = ranks.nlargest(n10).index.tolist()
    shorts = ranks.nsmallest(n10).index.tolist()
    w = pd.Series(0.0, index=px.columns)
    w.loc[longs] = 1.0 / len(longs)
    w.loc[shorts] = -1.0 / len(shorts)
    signals.append((e, w))
print('signals:', len(signals), 'first:', signals[0][0].date(), 'last:', signals[-1][0].date())
assert len(signals) == 236, len(signals)

# ---- daily WML gross returns + turnover costs (HQM convention) ----
wml_daily_gross = pd.Series(index=CAL, dtype=float)
cost_day = {}
prev_w = None
turnovers = []
exec_days = []
for k, (e, w) in enumerate(signals):
    nxt_month = e + pd.offsets.MonthBegin(1)
    exec_day = CAL[CAL >= nxt_month][0]
    exec_days.append(exec_day)
    if k + 1 < len(signals):
        nxt_month2 = signals[k + 1][0] + pd.offsets.MonthBegin(1)
        nxt_exec = CAL[CAL >= nxt_month2][0]
    else:
        nxt_exec = pd.Timestamp('2026-10-31')
    days = CAL[(CAL > exec_day) & (CAL <= nxt_exec)]
    turnover = float((w - prev_w).abs().sum()) if prev_w is not None else float(w.abs().sum())
    turnovers.append(turnover)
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
print('wml daily n:', len(wml_daily_net), 'avg monthly turnover:',
      round(float(np.mean(turnovers)), 3))

wml_m = monthly_returns(wml_daily_net)
print('wml monthly n:', len(wml_m), wml_m.index[0], '->', wml_m.index[-1])
assert len(wml_m) == 236

# ---- market state at each formation month-end ----
# SPY history extended to 2004-01 for the 24-month IB lookback (SPY_daily_extended.csv;
# strategy window itself unchanged, panel still from 2006-01).
spy_ext = pd.read_csv('SPY_daily_extended.csv', index_col=0, parse_dates=True)['Adj Close']
spy = load_adj('SPY')
spy_d = spy.pct_change()
spy_d_ext = spy_ext.pct_change()
me_ext = month_ends(spy_ext.index)
me_close_spy = spy_ext.loc[me_ext]
me_close_spy.index = me_close_spy.index.to_period('M')
IB, sig2m = [], []
for e in me:
    if e < pd.Timestamp('2007-02-28') or e > pd.Timestamp('2026-09-30'):
        continue
    p = e.to_period('M')
    cum24 = me_close_spy.loc[p] / me_close_spy.loc[p - 24] - 1
    ib = 1.0 if cum24 < 0 else 0.0
    window = spy_d_ext.loc[:e].tail(126)
    s2 = float(window.var(ddof=1))
    IB.append(ib)
    sig2m.append(s2)
IB = np.array(IB)
sig2m = np.array(sig2m)
print('IB=1 months:', int(IB.sum()), 'of', len(IB), '| sig2m mean:',
      round(float(sig2m.mean()), 6), '| max:', round(float(sig2m.max()), 6))

# ---- split 80/20 on holding months ----
n = len(wml_m)
k = int(n * 0.8)
print('split: screen n =', k, 'holdout n =', n - k,
      '| screen', wml_m.index[0], '->', wml_m.index[k - 1],
      '| holdout', wml_m.index[k], '->', wml_m.index[-1])
vbar = float(sig2m[:k][IB[:k] == 1].mean())
print('vbar (screen bear months mean sig2m):', round(vbar, 6),
      '| n bear months in screen:', int((IB[:k] == 1).sum()))
ibsig = IB * sig2m / vbar
mu_hat = 0.01973 - 0.00397 * ibsig  # decimal per month
print('mu_hat: mean', round(float(mu_hat.mean()), 4), '| min', round(float(mu_hat.min()), 4),
      '| max', round(float(mu_hat.max()), 4), '| negative months:', int((mu_hat < 0).sum()))

# ---- GJR-GARCH(1,1) on screening monthly WML net returns ----
def gjr_garch_fit(r):
    r = np.asarray(r, dtype=float)
    mu0 = r.mean()
    var0 = r.var(ddof=1)
    def nll(theta):
        mu, om, al, ga, be = theta
        if om <= 1e-12 or al < 0 or ga < 0 or be < 0 or al + be + ga / 2 >= 0.999:
            return 1e10
        eps = r - mu
        sig2 = np.empty_like(r)
        sig2[0] = var0
        ll = 0.0
        for t in range(len(r)):
            if t > 0:
                sig2[t] = om + al * eps[t - 1] ** 2 + ga * eps[t - 1] ** 2 * (eps[t - 1] < 0) \
                    + be * sig2[t - 1]
            if sig2[t] <= 0:
                return 1e10
            ll += 0.5 * (np.log(2 * np.pi * sig2[t]) + eps[t] ** 2 / sig2[t])
        return ll
    best = None
    for x0 in ([mu0, var0 * 0.1, 0.05, 0.05, 0.85],
               [mu0, var0 * 0.05, 0.10, 0.10, 0.75],
               [mu0, var0 * 0.2, 0.02, 0.02, 0.90]):
        res = minimize(nll, x0, method='Nelder-Mead',
                       options={'maxiter': 20000, 'xatol': 1e-8, 'fatol': 1e-8})
        if best is None or res.fun < best.fun:
            best = res
    mu, om, al, ga, be = best.x
    return {'mu': float(mu), 'omega': float(om), 'alpha': float(al),
            'gamma': float(ga), 'beta': float(be),
            'persistence': float(al + be + ga / 2), 'nll': float(best.fun)}

screen_r = wml_m.iloc[:k].values
garch = gjr_garch_fit(screen_r)
print('GARCH fit (screening):', {kk: round(vv, 6) for kk, vv in garch.items()})

def gjr_forecast_var(r_full, params):
    """One-step-ahead forecast variance for each month, params frozen;
    recursion uses realized residuals (known by t-1)."""
    r = np.asarray(r_full, dtype=float)
    mu = params['mu']
    eps = r - mu
    var0 = float(np.var(r[:k], ddof=1))
    sig2 = np.empty_like(r)
    sig2[0] = var0
    for t in range(1, len(r)):
        sig2[t] = (params['omega'] + params['alpha'] * eps[t - 1] ** 2
                   + params['gamma'] * eps[t - 1] ** 2 * (eps[t - 1] < 0)
                   + params['beta'] * sig2[t - 1])
    return sig2

var_f = gjr_forecast_var(wml_m.values, garch)
print('forecast var: screening mean', round(float(var_f[:k].mean()), 6),
      '| holdout mean', round(float(var_f[k:].mean()), 6),
      '| realized var screening', round(float(np.var(screen_r, ddof=1)), 6))

# ---- dynamic weights with lambda calibration (iterate) ----
def build_weights(lam):
    return mu_hat / (2 * lam * var_f)

def dyn_monthly_from_weights(w_arr):
    """Monthly dynamic returns from per-holding weights: rebuild daily series
    (w_k x gross daily, costs scaled) then calendar-month compound."""
    dyn_daily = pd.Series(index=CAL, dtype=float)
    prev_w_dyn = None
    for kk, (e, w) in enumerate(signals):
        exec_day = exec_days[kk]
        if kk + 1 < len(signals):
            nxt_exec = exec_days[kk + 1]
        else:
            nxt_exec = pd.Timestamp('2026-10-31')
        days = CAL[(CAL > exec_day) & (CAL <= nxt_exec)]
        wk = w_arr[kk]
        dyn_daily.loc[days] = wk * wml_daily_gross.loc[days].fillna(0.0)
        # costs on exec_day: scaled WML turnover + rescaling cost
        cst = wk * cost_day.get(exec_day, 0.0)
        if prev_w_dyn is not None:
            cst += 0.001 * abs(wk - prev_w_dyn)
        if exec_day in dyn_daily.index and not np.isnan(dyn_daily.loc[exec_day]):
            dyn_daily.loc[exec_day] -= cst
        elif exec_day in dyn_daily.index:
            dyn_daily.loc[exec_day] = -cst
        prev_w_dyn = wk
    dyn_daily = dyn_daily.dropna()
    return monthly_returns(dyn_daily), dyn_daily

lam = 1.0
for it in range(3):
    w_arr = build_weights(lam)
    dyn_m, dyn_daily = dyn_monthly_from_weights(w_arr)
    ratio = float(dyn_m.iloc[:k].std(ddof=1) / wml_m.iloc[:k].std(ddof=1))
    print(f'lambda iter {it}: lam={lam:.4f} screening vol ratio dyn/WML = {ratio:.4f}')
    if abs(ratio - 1.0) < 0.02:
        break
    lam = lam * ratio
w_dyn = build_weights(lam)
dyn_m, dyn_daily = dyn_monthly_from_weights(w_dyn)
print('final lambda:', round(float(lam), 4), '| w: mean', round(float(w_dyn.mean()), 3),
      '| min', round(float(w_dyn.min()), 3), '| max', round(float(w_dyn.max()), 3),
      '| negative:', int((w_dyn < 0).sum()), '| |w|>2:', int((np.abs(w_dyn) > 2).sum()))

# ---- cvol diagnostic (paper): scale by 126d realized WML vol, calibrated on screen ----
wml_daily_std126 = wml_daily_net.rolling(126).std(ddof=1) * np.sqrt(252)
sig_ann = []
for e in [s[0] for s in signals]:
    v = wml_daily_std126.loc[:e].iloc[-1] if len(wml_daily_std126.loc[:e]) else np.nan
    sig_ann.append(v)
sig_ann = np.array(sig_ann, dtype=float)
sig_ann = np.where(np.isnan(sig_ann) | (sig_ann <= 0), np.nan, sig_ann)
# fill early NaNs with first valid
first_valid = int(np.where(~np.isnan(sig_ann))[0][0])
sig_ann[:first_valid] = sig_ann[first_valid]
# calibrate scale so screening vol matches WML screening vol
def cvol_monthly(scale):
    w_arr = scale / sig_ann
    m, _ = dyn_monthly_from_weights(w_arr)
    return m
scale = float(wml_m.iloc[:k].std(ddof=1) * 12 ** 0.5)  # placeholder, iterate below
# iterate scale: cvol monthly vol scales ~linearly in scale (approx)
for it in range(3):
    cvol_m = cvol_monthly(scale)
    ratio = float(cvol_m.iloc[:k].std(ddof=1) / wml_m.iloc[:k].std(ddof=1))
    print(f'cvol iter {it}: scale={scale:.4f} ratio={ratio:.4f}')
    if abs(ratio - 1.0) < 0.02:
        break
    scale = scale * ratio
w_cvol = scale / sig_ann
cvol_m, cvol_daily = dyn_monthly_from_weights(w_cvol)
print('cvol w: mean', round(float(w_cvol.mean()), 3), '| min', round(float(w_cvol.min()), 3),
      '| max', round(float(w_cvol.max()), 3))

# ---- Gupta diagnostic: exposure = min(2, 0.12 / 6m annualized vol) ----
w_gupta = np.minimum(2.0, 0.12 / sig_ann)
gupta_m, gupta_daily = dyn_monthly_from_weights(w_gupta)
print('gupta w: mean', round(float(w_gupta.mean()), 3), '| min', round(float(w_gupta.min()), 3),
      '| max', round(float(w_gupta.max()), 3))

# ---- reports ----
spy = load_adj('SPY')
spy_m = monthly_returns(spy.pct_change().loc[wml_daily_net.index])
common = wml_m.index.intersection(spy_m.index)
spy_m = spy_m.loc[common]

def full_report(name, daily, monthly, legs, extra=None):
    out = report(name, daily, monthly, 12, spy, spy_m, legs,
                 f'{monthly.index[0].strftime("%Y-%m")}->{monthly.index[-1].strftime("%Y-%m")}')
    out['screen_dates'] = [str(monthly.index[0].date()),
                           str(monthly.index[k - 1].date())]
    out['holdout_dates'] = [str(monthly.index[k].date()),
                            str(monthly.index[-1].date())]
    if extra:
        out.update(extra)
    return out

legs = int(sum(100 for _ in signals))  # ~100 legs/month; exact below
legs_exact = 0
for e, w in signals:
    legs_exact += int((w != 0).sum())
print('legs exact:', legs_exact)

results = {}
results['static_wml'] = full_report('r25-dynamic-momentum-static-wml',
                                    wml_daily_net, wml_m, legs_exact)
results['dynamic'] = full_report('r25-dynamic-momentum', dyn_daily, dyn_m,
                                 legs_exact,
                                 {'lambda': round(float(lam), 4),
                                  'garch': {kk: round(vv, 6) for kk, vv in garch.items()},
                                  'vbar': round(vbar, 6),
                                  'w_mean': round(float(w_dyn.mean()), 3),
                                  'w_min': round(float(w_dyn.min()), 3),
                                  'w_max': round(float(w_dyn.max()), 3),
                                  'w_negative': int((w_dyn < 0).sum())})
results['cvol'] = full_report('r25-dynamic-momentum-cvol-diag', cvol_daily, cvol_m,
                              legs_exact, {'scale': round(float(scale), 4)})
results['gupta'] = full_report('r25-dynamic-momentum-gupta-diag', gupta_daily, gupta_m,
                               legs_exact)

for name, out in results.items():
    print('=====', name, 'compliant:', out['compliant'])
    for sec in ('screen', 'holdout', 'bear', 'full'):
        print(' ', sec, {kk: fmt(vv) for kk, vv in out[sec].items()})
    json.dump(out, open(f'results_{name}.json', 'w'), indent=1)
print('saved results_*.json')
