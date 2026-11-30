import os, io, zipfile, urllib.request, pandas as pd
os.makedirs('sol1h', exist_ok=True)
base='https://data.binance.vision/data/spot/monthly/klines/SOLUSDT/1h'
frames=[]
y, m = 2020, 8
while (y, m) <= (2026, 10):
    ym = f'{y:04d}-{m:02d}'
    url = f'{base}/SOLUSDT-1h-{ym}.zip'
    fn = f'sol1h/{ym}.zip'
    if not os.path.exists(fn):
        try: urllib.request.urlretrieve(url, fn)
        except Exception as e: print('MISS', ym, e); break
    try:
        z = zipfile.ZipFile(fn)
        df = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), header=None,
                         usecols=[0,1,2,3,4], names=['ts','open','high','low','close'])
        df['ts']=df['ts'].astype('int64')
        df.loc[df['ts']>10**15,'ts']=df.loc[df['ts']>10**15,'ts']//1000
        df=df[(df['ts']>1400000000000)&(df['ts']<1800000000000)]
        frames.append(df); print('ok', ym, len(df), flush=True)
    except Exception as e: print('BAD', ym, e); break
    m+=1
    if m==13: y,m=y+1,1
all1=pd.concat(frames).drop_duplicates('ts').sort_values('ts')
all1['dt']=pd.to_datetime(all1['ts'], unit='ms', utc=True)
all1=all1[(all1['dt']>='2020-08-11')&(all1['dt']<='2026-10-31 23:00:00+00:00')]
all1.to_pickle('sol1h.pkl')
print('TOTAL bars:', len(all1), all1['dt'].iloc[0], '->', all1['dt'].iloc[-1])
