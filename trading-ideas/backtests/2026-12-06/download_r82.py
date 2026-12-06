import yfinance as yf, pandas as pd
tickers = ['SPY','QQQ','TLT','TLH','GLD','SLV','XLU','XLI','DBB','UUP']
for t in tickers:
    df = yf.download(t, start='2007-06-01', end='2026-12-01', auto_adjust=True, progress=False)
    if df.empty:
        print(t, 'EMPTY'); continue
    if isinstance(df.columns, pd.MultiIndex):
        close = df['Close'][t]
    else:
        close = df['Close']
    close = pd.Series(close.values, index=close.index, name=t)
    close.to_csv(f'{t}_r82.csv')
    print(t, close.index[0].date(), '->', close.index[-1].date(), 'rows:', len(close), 'nan:', int(close.isna().sum()))
