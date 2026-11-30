import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
import lib

close = pd.read_pickle('panel_close.pkl')
vol = pd.read_pickle('panel_vol.pkl')
sp500 = [t for t in open('sp500_tickers.txt').read().split() if t in close.columns]
close = close[sp500]; vol = vol[sp500]
spy = close['SPY'] if 'SPY' in close.columns else None
# SPY is not in sp500 list; load from panel (extra tickers) directly
close_all = pd.read_pickle('panel_close.pkl')
spy_px = close_all['SPY'].dropna()
spy_ret = spy_px.pct_change()

ret = close.pct_change()
dvol = close * vol  # dollar volume
illiq_ratio = ret.abs() / dvol.replace(0, np.nan)

# month-end dates (last trading day of each month)
# use actual last trading day per month
month_ends = close.groupby(close.index.to_period('M')).tail(1).index
month_ends = pd.DatetimeIndex(sorted(month_ends))
print('month-ends:', len(month_ends), month_ends[0], month_ends[-1], flush=True)

# --- signals at each month-end ---
# Amihud: 63-trading-day lookback
illiq_63 = illiq_ratio.rolling(63, min_periods=40).mean()
vol_63 = ret.rolling(63, min_periods=40).std()
# MAX / IVOL: prior calendar month
def month_signal(idx_pos):
    """signals computed at month-end idx_pos (formation), using prior calendar month rows."""
    T = month_ends[idx_pos]
    # FIX 2026-11-08: signals at month-end T must use T's own (just-ended) calendar
    # month. The first version used the month BEFORE T (prev_m), making every
    # MAX/IVOL signal one month stale vs the pre-register (hold month m uses
    # signals from month m-1, not m-2). Caught by the independent recheck.
    prev_m = T.to_period('M')
    rows = ret.loc[ret.index.to_period('M') == prev_m]
    sret = spy_ret.loc[spy_ret.index.to_period('M') == prev_m]
    maxv = rows.max()
    # IVOL: residual std from regression on SPY (vectorized)
    common = rows.index.intersection(sret.index)
    R = rows.loc[common].values  # days x stocks
    s = sret.loc[common].values
    n = (~np.isnan(R)).sum(axis=0)
    valid = n >= 15
    sc = s - np.nanmean(s)
    Rc = R - np.nanmean(R, axis=0)
    cov = np.nansum(Rc * sc[:, None], axis=0) / np.maximum(n - 1, 1)
    var_s = np.nansum(sc ** 2) / max(len(s) - 1, 1)
    beta = np.where(valid, cov / var_s, np.nan)
    resid = R - beta[None, :] * s[:, None]
    ivol = np.where(valid, np.nanstd(resid, axis=0, ddof=1), np.nan)
    return pd.Series(maxv.values, index=rows.columns), pd.Series(ivol, index=rows.columns)

signals = {}
for i, T in enumerate(month_ends):
    il = illiq_63.loc[T]; v3 = vol_63.loc[T]
    mx, iv = month_signal(i)
    signals[T] = {'illiq': il, 'vol3m': v3, 'max': mx, 'ivol': iv}
    if i % 60 == 0:
        print('signals', i, T.date(), flush=True)
json.dump({str(k): 'ok' for k in signals}, open('signals_done.json','w'))
import pickle
pickle.dump(signals, open('signals.pkl','wb'))
print('signals done', len(signals))
