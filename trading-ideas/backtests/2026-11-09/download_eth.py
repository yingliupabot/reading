import os, io, zipfile, urllib.request, pandas as pd
from datetime import date
os.makedirs('eth5m', exist_ok=True)
base='https://data.binance.vision/data/spot/monthly/klines/ETHUSDT/5m'
frames=[]
y, m = 2017, 8
today = date(2026, 11, 8)
while (y, m) <= (2026, 11):
    ym = f'{y:04d}-{m:02d}'
    url = f'{base}/ETHUSDT-5m-{ym}.zip'
    fn = f'eth5m/{ym}.zip'
    if not os.path.exists(fn):
        try:
            urllib.request.urlretrieve(url, fn)
        except Exception as e:
            print('MISS', ym, e); break
    try:
        z = zipfile.ZipFile(fn)
        name = z.namelist()[0]
        df = pd.read_csv(io.BytesIO(z.read(name)), header=None,
                         usecols=[0,4], names=['ts','close'])
        frames.append(df)
        print('ok', ym, len(df), flush=True)
    except Exception as e:
        print('BAD', ym, e); break
    m += 1
    if m == 13: y, m = y+1, 1
all5 = pd.concat(frames).drop_duplicates('ts').sort_values('ts')
all5['dt'] = pd.to_datetime(all5['ts'], unit='ms', utc=True)
all5 = all5[(all5['dt'] >= '2017-08-17') & (all5['dt'] <= '2026-11-08 23:55:00+00:00')]
all5.to_pickle('eth5m.pkl')
print('TOTAL bars:', len(all5), 'range:', all5['dt'].iloc[0], '->', all5['dt'].iloc[-1])
