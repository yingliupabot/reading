"""r15-fed-model: count position switches 2006-2026 BEFORE any full backtest.
If switches < 100 -> blocked (per PRE_REGISTER), do not run full backtest.
Data: multpl S&P 500 earnings yield (monthly, trailing E/P), FRED DGS10 monthly mean,
^GSPC monthly returns, TB3MS as risk-free for the expanding predictive regression.
Signal: YG = ln(1+E/P) - ln(1+Y); expanding OLS of next-month excess return on YG;
predicted excess > 0 -> SPY next month, else SHY.
"""
import pandas as pd, numpy as np, re
df = pd.read_html('multpl_s-p-500-earnings-yield.html')[0]
df['Date'] = pd.to_datetime(df['Date'])
df['Value'] = df['Value'].astype(str).str.replace(r'[^0-9.]', '', regex=True).astype(float) / 100
ey = pd.Series(df['Value'].values, index=df['Date']).sort_index()
print('multpl rows parsed:', len(ey))
print('E/P range:', ey.index.min().date(), '->', ey.index.max().date())

# --- DGS10 monthly mean ---
dgs = pd.read_csv('fred_DGS10.csv', parse_dates=['observation_date'], index_col='observation_date')
dgs = dgs['DGS10'].replace('.', np.nan).astype(float) / 100
dgs_m = dgs.resample('M').mean()

# --- GSPC monthly returns + TB3MS ---
gspc = pd.read_csv('GSPC_daily.csv', index_col=0, parse_dates=True)['Adj Close']
gspc_m = gspc.resample('M').last()
gspc_ret = gspc_m.pct_change()
tb = pd.read_csv('fred_TB3MS.csv', parse_dates=['observation_date'], index_col='observation_date')['TB3MS'] / 100 / 12  # monthly rf
excess = gspc_ret - tb.reindex(gspc_ret.index, method='ffill')

# --- align monthly from 1962 ---
idx = pd.date_range('1962-01-31', '2026-10-31', freq='M')
ey_m = ey.reindex(idx, method='ffill')
y_m = dgs_m.reindex(idx).ffill()
yg = np.log1p(ey_m) - np.log1p(y_m)
ex = excess.reindex(idx)

# expanding OLS: predict excess(t+1) from YG(t); fit on data up to t
# need YG(t-1) -> excess(t) pairs for fitting
pairs = pd.DataFrame({'yg_lag': yg.shift(1), 'ex': ex}).dropna()
pos = {}  # month-end decision -> 1 SPY / 0 SHY for NEXT month
for t in pairs.index:
    hist = pairs.loc[pairs.index < t]
    if len(hist) < 24:
        continue
    X = np.column_stack([np.ones(len(hist)), hist['yg_lag'].values])
    beta, *_ = np.linalg.lstsq(X, hist['ex'].values, rcond=None)
    pred = beta[0] + beta[1] * yg.loc[t]
    pos[t] = 1 if pred > 0 else 0

pos = pd.Series(pos).sort_index()
print('decisions:', len(pos), pos.index.min().date(), '->', pos.index.max().date())
print('SPY months:', int(pos.sum()), 'SHY months:', int((1-pos).sum()))
# switches within 2006-01 -> 2026-10 (decisions whose NEXT month is in window)
sw = pos.loc['2006-01-31':'2026-09-30']  # decision at Sep 2026 governs Oct 2026
switches = int(sw.diff().abs().sum())
print('SWITCHES 2006-2026 (decisions Jan2006..Sep2026):', switches)
print('first 10 decisions:', pos.loc['2006-01-31':'2006-12-31'].to_dict())
import json
json.dump({'switches': switches, 'n_decisions': len(pos),
           'spy_months': int(pos.loc['2006-01-31':'2026-09-30'].sum()),
           'window': '2006-01..2026-10'},
          open('fedmodel_count.json','w'), indent=1)
