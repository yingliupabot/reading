import pandas as pd, numpy as np, pickle

q = pd.read_csv('QQQ_ohlc.csv', index_col=0, parse_dates=True)
print('QQQ range:', q.index.min().date(), '->', q.index.max().date(), 'rows:', len(q))
h, l, c = q['High'], q['Low'], q['Close']
hh = h.rolling(2).max(); ll = l.rolling(2).min()
wr = (hh - c) / (hh - ll) * (-100)
sig = (wr < -90)
s = sig.loc['2013-01-09':]
print('Williams %R(2)<-90 signal days 2013-01-09->2026-11-20:', int(s.sum()))
starts = int(((s == 1) & (s.shift(1).fillna(0) == 0)).sum())
print('signal episodes (clusters of consecutive signal days):', starts)
# top-up holding days: entry next open after first signal day, exit on close > prior day high
# count total days at 2x under the rule
idx = q.index
close, high, op = q['Close'], q['High'], q['Open']
in_top = pd.Series(False, index=idx)
lever_days = 0
i = 0
dates = list(idx)
pos = {d: False for d in dates}
active = False
for k in range(1, len(dates)):
    d = dates[k]
    prev = dates[k-1]
    if not active and sig.loc[prev]:
        active = True  # entered at today's open
    if active:
        lever_days += 1
        if close.loc[d] > high.loc[prev]:
            active = False  # exit at today's close
print('days held at 2x (entry next open after signal, exit close>prior high):', lever_days)
print('fraction of days at 2x:', round(lever_days / len(dates), 4))

p = pickle.load(open('panel_close.pkl', 'rb'))
print('panel type:', type(p), 'shape:', getattr(p, 'shape', None))
print('n tickers:', len(p.columns) if hasattr(p, 'columns') else '?')
print('date range:', p.index.min(), '->', p.index.max())
print('tickers sample:', list(p.columns)[:15])
