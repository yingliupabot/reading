import yfinance as yf, pandas as pd, time, sys
tickers = [l.strip() for l in open('sp500_tickers.txt') if l.strip()]
extra = ['QQQ','BTC-USD','SPY','^VIX','XLB','XLE','XLF','XLI','XLK','XLP','XLU','XLV','XLY']
all_t = tickers + extra
print('total tickers:', len(all_t), flush=True)
t0=time.time()
df = yf.download(all_t, start='2006-01-01', end='2026-11-08', auto_adjust=False,
                 progress=False, threads=True, group_by='ticker')
print('downloaded in %.0fs' % (time.time()-t0), flush=True)
df.to_pickle('panel_raw.pkl')
# save per-field frames for easy reuse
close = pd.DataFrame({t: df[t]['Adj Close'] for t in all_t if t in df.columns.get_level_values(0)})
vol = pd.DataFrame({t: df[t]['Volume'] for t in all_t if t in df.columns.get_level_values(0)})
close.to_pickle('panel_close.pkl'); vol.to_pickle('panel_vol.pkl')
print('close shape', close.shape, 'vol shape', vol.shape)
print('close coverage: rows with >=400 non-NaN:', (close.notna().sum(axis=1)>=400).sum(), 'of', len(close))
print('first/last:', close.index.min(), close.index.max())
missing = [t for t in all_t if close[t].isna().all()]
print('all-NaN tickers:', len(missing), missing[:20])
