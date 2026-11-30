"""r20-factor-momentum — 因子动量（Ehsani & Linnainmaa 2022，时序版）。
Spec: PRE_REGISTER.md §2. French 6 因子月频，12-1 形成，符号多空等权，月末决策、下月持有。
成本：单边 5bps x 总换手，执行日扣。legs = 初始 6 + 符号翻转数。
熊市段：因子只有月频，策略日收益 = 当月净收益在当月 SPY 交易日内均匀摊分（成本留执行日），
再走 lib.report() 日频熊市段逻辑；数学上 ≡ 月频熊市段 Sharpe（√12），见 PRE_REGISTER §2。
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
from lib import load_daily, report, monthly_returns, fmt

def parse_french(path, cols):
    lines = open(path).read().splitlines()
    rows = []
    for l in lines:
        parts = l.split(',')
        if len(parts) >= 2 and parts[0].strip().isdigit() and len(parts[0].strip()) == 6:
            rows.append([p.strip() for p in parts])
    df = pd.DataFrame(rows, columns=['yyyymm'] + cols)
    df['date'] = pd.to_datetime(df['yyyymm'], format='%Y%m')
    df = df.set_index('date')
    for c in cols:
        df[c] = pd.to_numeric(df[c], errors='coerce') / 100.0
    return df

ff3 = parse_french('downloads/french/F-F_Research_Data_Factors.csv', ['Mkt-RF', 'SMB', 'HML', 'RF'])
ff5 = parse_french('downloads/french5/F-F_Research_Data_5_Factors_2x3.csv', ['Mkt-RF', 'SMB', 'HML', 'RMW', 'CMA', 'RF'])
mom = parse_french('downloads/frenchmom/F-F_Momentum_Factor.csv', ['UMD'])
F = pd.DataFrame({'Mkt-RF': ff3['Mkt-RF'], 'SMB': ff3['SMB'], 'HML': ff3['HML'],
                  'RMW': ff5['RMW'], 'CMA': ff5['CMA'], 'UMD': mom['UMD']})
F.index = F.index + pd.offsets.MonthEnd(0)  # month-end index, aligned with ts
FACTORS = ['Mkt-RF', 'SMB', 'HML', 'RMW', 'CMA', 'UMD']

SPY = load_daily('SPY')
CAL = SPY.index  # SPY trading-day calendar
SPY_M = SPY.resample('M').last().pct_change()

months = pd.period_range('2006-10', '2026-09', freq='M')
strat_m = pd.Series(index=[p.to_timestamp('M') for p in months], dtype=float)
cost_m = pd.Series(index=[p.to_timestamp('M') for p in months], dtype=float)
legs = 0
flips = 0
prev_w = {}
prev_sign = {}
exec_cost = {}  # exec_day (Timestamp) -> cost

for t in months:
    ts = t.to_timestamp('M')  # month-end of holding month t
    # formation months t-12..t-2 (11 months), all known by end of t-1
    f_start = ts - pd.offsets.MonthEnd(12)
    f_end = ts - pd.offsets.MonthEnd(2)
    form = F.loc[(F.index >= f_start) & (F.index <= f_end)]
    assert len(form) == 11, (t, len(form))
    cum = (1 + form).prod() - 1
    sign = np.sign(cum)
    longs = [f_ for f_ in FACTORS if sign[f_] > 0]
    shorts = [f_ for f_ in FACTORS if sign[f_] < 0]
    assert longs and shorts, (t, longs, shorts)
    w = {f_: 0.5 / len(longs) for f_ in longs}
    w.update({f_: -0.5 / len(shorts) for f_ in shorts})
    # legs: initial entries + sign flips (factor enters a side it was not on)
    for f_ in FACTORS:
        if f_ not in prev_sign:
            legs += 1
        elif prev_sign[f_] != sign[f_]:
            legs += 1
            flips += 1
    turnover = sum(abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) for k in set(prev_w) | set(w))
    cost = turnover * 0.0005
    # holding return in month t (factors' realized returns)
    gross = sum(w[f_] * F.at[ts, f_] for f_ in FACTORS)
    strat_m[ts] = gross - cost
    cost_m[ts] = cost
    # exec day = first trading day of holding month t
    m_days = CAL[(CAL >= ts.replace(day=1)) & (CAL <= ts)]
    assert len(m_days) > 0, t
    exec_cost[m_days[0]] = cost
    prev_w, prev_sign = w, dict(sign)

print('months:', len(strat_m), '| legs:', legs, '| flips:', flips)
print('cost/month mean %.5f max %.5f' % (cost_m.mean(), cost_m.max()))

# daily strategy series: spread each month's net return evenly over its trading days,
# except exec day carries the cost separately (so exec-day return = spread - cost,
# other days = spread of gross). Reconstruct: gross spread + cost only on exec day.
strat_daily = pd.Series(index=CAL[(CAL >= pd.Timestamp('2006-10-01')) & (CAL <= pd.Timestamp('2026-09-30'))], dtype=float)
for t in months:
    ts = t.to_timestamp('M')
    m_days = CAL[(CAL >= ts.replace(day=1)) & (CAL <= ts)]
    gross = strat_m[ts] + cost_m[ts]
    strat_daily.loc[m_days] = gross / len(m_days)
for d, c in exec_cost.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c
strat_daily = strat_daily.dropna()

# SPY monthly benchmark aligned to holding months
spy_m = SPY_M.loc[strat_m.index]
assert len(spy_m) == len(strat_m) and spy_m.isna().sum() == 0

out = report('r20-factor-momentum', strat_daily, strat_m, 12, SPY, spy_m, legs, '2006-10->2026-09')
out['flips'] = int(flips)
out['formation'] = '12-1 (t-12..t-2), sign long/short, equal weight within each side'
out['bear_note'] = 'factor returns are monthly only; strat daily = monthly net return spread evenly over the month trading days (cost kept on exec day); bear Sharpe (daily, sqrt252) is mathematically identical to monthly bear Sharpe (sqrt12)'
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open('results_factor_momentum.json', 'w'), indent=2, ensure_ascii=False)
