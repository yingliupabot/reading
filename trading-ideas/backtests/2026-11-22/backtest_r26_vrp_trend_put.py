"""r26-vrp-trend-put — A12 VRP-timed PUT + 200DMA trend blend (PRE_REGISTER §4 + §4a).
Signal at month-end T using data through T-1 (1-day lag):
  spread = VIX - 21d realized vol of SPY (annualized %)
  PUT weight = expanding percentile rank of the spread
  remainder -> SPY if SPY close > 200DMA, else BIL (cash 0% before BIL data
  starts 2007-05-30; disclosed, affected months counted below).
Weights apply to the following month. Cost 0.0005 * sum|dw| per rebalance.
Window 2006-10->2026-11 (242 mo; first month with computable 200DMA).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
from lib import report, fmt

SPY = pd.read_csv('SPY_daily.csv', index_col=0, parse_dates=True)['Adj Close'].sort_index()
SPY_D = SPY.pct_change(fill_method=None).dropna()
VIX = pd.read_csv('cboe_VIX.csv', parse_dates=['DATE']).set_index('DATE')['CLOSE'].sort_index()
PUT = pd.read_csv('cboe_PUT.csv', parse_dates=['DATE']).set_index('DATE').sort_index()
PUT = PUT[PUT.columns[0]].astype(float)
PUT_D = PUT.pct_change(fill_method=None).dropna()
BIL = pd.read_csv('BIL_daily.csv', index_col=0, parse_dates=True)['Adj Close'].sort_index()
BIL_D = BIL.pct_change(fill_method=None).dropna()

# daily signals
rv21 = SPY_D.rolling(21).std(ddof=1) * np.sqrt(252) * 100
spread = VIX - rv21
spread = spread.dropna()
dma200 = SPY.rolling(200).mean()

# month-end signal dates: last trading day of month; signal uses T-1
cal = SPY.index
month_ends = cal.to_series().resample('M').last().values
# build signal for each month-end (decision for NEXT month)
signals = {}  # held month Period -> (w_put, w_spy, w_bil)
spread_hist = spread[spread.index < pd.Timestamp('2006-10-01')]  # history before first signal
n_bil_cash = 0
for me in month_ends:
    me = pd.Timestamp(me)
    sig_date = cal[cal < me][-1]  # T-1
    if sig_date < dma200.first_valid_index():
        continue
    s = float(spread.loc[sig_date])
    hist = spread[spread.index <= sig_date]
    w_put = float((hist <= s).mean())
    above = float(SPY.loc[sig_date]) > float(dma200.loc[sig_date])
    w_spy = (1 - w_put) if above else 0.0
    w_bil = 0.0 if above else (1 - w_put)
    held = (me + pd.offsets.MonthBegin(1)).to_period('M')
    if held > pd.Period('2026-11', 'M'):
        break
    signals[held] = (w_put, w_spy, w_bil)

print('first signal month:', min(signals), 'n months:', len(signals))
# monthly sleeve returns
def mret(dr):
    m = (1 + dr).resample('M').prod() - 1
    m.index = m.index.to_period('M')
    return m
spy_m, put_m, bil_m = mret(SPY_D), mret(PUT_D), mret(BIL_D)

rows, prev_w = [], np.array([0.0, 0.0, 1.0])
for m in sorted(signals):
    w = np.array(signals[m])
    rp = float(put_m.loc[m])
    rs = float(spy_m.loc[m])
    if m in bil_m.index:
        rb = float(bil_m.loc[m])
    else:
        rb = 0.0
        if w[2] > 0:
            n_bil_cash += 1
    cost = 0.0005 * float(np.abs(w - prev_w).sum())
    r = w[0]*rp + w[1]*rs + w[2]*rb - cost
    rows.append((m, r))
    prev_w = w
strat_m = pd.Series({m: r for m, r in rows})
print(f'months with BIL weight>0 but no BIL data (cash 0% used): {n_bil_cash}')
print(f"mean PUT weight: {np.mean([v[0] for v in signals.values()]):.3f}; "
      f"months fully in BIL: {sum(1 for v in signals.values() if v[2] > 0.999)}; "
      f"months fully in SPY remainder: {sum(1 for v in signals.values() if v[1] > 0 and v[2]==0)}")

# daily series for bear segment: within-month sleeve mix, cost on first trading day
strat_d = pd.Series(index=SPY_D.index, dtype=float)
prev_w = np.array([0.0, 0.0, 1.0])
for m in sorted(signals):
    w = np.array(signals[m])
    days = SPY_D[SPY_D.index.to_period('M') == m].index
    rp_d = PUT_D.reindex(days)
    rs_d = SPY_D.reindex(days)
    rb_d = BIL_D.reindex(days).fillna(0.0)
    strat_d.loc[days] = w[0]*rp_d + w[1]*rs_d + w[2]*rb_d
    cost = 0.0005 * float(np.abs(w - prev_w).sum())
    strat_d.loc[days[0]] -= cost
    prev_w = w
strat_d = strat_d.dropna()
spy_m_win = spy_m.loc[strat_m.index]

out = report('r26-vrp-trend-put', strat_d, strat_m, 12, SPY, spy_m_win, len(strat_m), '2006-11->2026-11')
print(f"== r26-vrp-trend-put n={len(strat_m)} "
      f"screen {fmt(out['screen']['strat_sharpe'])}/{fmt(out['screen']['spy_sharpe'])} "
      f"gate {fmt(out['screen']['gate'])} pass={out['screen']['pass']} | "
      f"holdout {fmt(out['holdout']['strat_sharpe'])}/{fmt(out['holdout']['spy_sharpe'])} "
      f"gate {fmt(out['holdout']['gate'])} pass={out['holdout']['pass']} | "
      f"bear {fmt(out['bear']['strat_sharpe'])}/{fmt(out['bear']['spy_sharpe'])} "
      f"pass={out['bear']['pass']} | full {fmt(out['full']['strat_sharpe'])}/{fmt(out['full']['spy_sharpe'])} "
      f"cum {fmt(out['full']['strat_cum']*100,1)}%/{fmt(out['full']['spy_cum']*100,1)}% "
      f"mdd {fmt(out['full']['strat_maxdd']*100,1)}% | COMPLIANT={out['compliant']}")
json.dump(out, open('results_r26-vrp-trend-put.json', 'w'), indent=1, default=str)
json.dump({'weights': {str(k): [round(float(x), 4) for x in v] for k, v in signals.items()}},
          open('results_r26-vrp-trend-put_weights.json', 'w'), indent=1)
