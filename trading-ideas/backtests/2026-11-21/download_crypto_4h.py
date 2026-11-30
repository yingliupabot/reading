"""Download OKX 4h closes for the r25-crypto-rev24h universe (33 coins).
OKX semantics (verified): after=X returns candles EARLIER than X, newest first.
Walk backward with after=<oldest_ts>, limit=300, until 2022-01-01.
Saves crypto_4h.pkl: DataFrame, 4h UTC index, columns = symbols, values = close.
"""
import urllib.request, json, time, pandas as pd

def get(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())
        except Exception as e:
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))

U = json.load(open('crypto_universe.json'))['universe']
START_MS = 1640995200000  # 2022-01-01 00:00 UTC
END_MS = 1795262400000    # 2026-11-21 12:00 UTC (last complete 4h bar)

all_series = {}
for u in U:
    inst = u['okx_inst']
    sym = u['symbol']
    rows = []
    after = END_MS + 1
    while True:
        d = get(f'https://www.okx.com/api/v5/market/history-candles?instId={inst}'
                f'&bar=4H&after={after}&limit=300')
        data = d.get('data', [])
        if not data:
            break
        rows.extend(data)
        oldest = int(data[-1][0])
        if oldest <= START_MS:
            break
        after = oldest
        time.sleep(0.15)
    # rows: [ts, open, high, low, close, vol, ...], newest first
    rows = sorted(rows, key=lambda r: int(r[0]))
    ts = pd.to_datetime([int(r[0]) for r in rows], unit='ms', utc=True)
    cl = pd.Series([float(r[4]) for r in rows], index=ts, name=sym)
    cl = cl[~cl.index.duplicated(keep='first')]
    all_series[sym] = cl
    print(sym, inst, 'bars:', len(cl), 'range:', cl.index.min(), '->', cl.index.max(),
          flush=True)

df = pd.DataFrame(all_series).sort_index()
df = df[(df.index >= pd.Timestamp('2022-01-01', tz='UTC')) &
        (df.index <= pd.Timestamp('2026-11-20 12:00', tz='UTC'))]
print('panel shape:', df.shape)
print('missing per coin (bars):')
print(df.isna().sum().to_string())
df.to_pickle('crypto_4h.pkl')
print('wrote crypto_4h.pkl')
