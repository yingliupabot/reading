"""BTC daily closes via data.binance.vision monthly 1d klines zips (no key)."""
import requests, zipfile, io, datetime, os
BASE = os.path.dirname(os.path.abspath(__file__))
rows = []
y, m = 2018, 2
while (y, m) <= (2026, 12):
    url = f"https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-{y}-{m:02d}.zip"
    r = requests.get(url, timeout=60)
    if r.status_code != 200:
        print(f"{y}-{m:02d}: HTTP {r.status_code}")
        break
    z = zipfile.ZipFile(io.BytesIO(r.content))
    name = z.namelist()[0]
    for line in z.read(name).decode().splitlines():
        p = line.split(",")
        ts = int(p[0])
        while ts > 9999999999999:  # normalize micro -> milli
            ts //= 1000
        d = datetime.datetime.fromtimestamp(ts/1000, datetime.timezone.utc).date().isoformat()
        rows.append((d, float(p[4])))
    if m == 12:
        y, m = y+1, 1
    else:
        m += 1
rows = sorted(set(rows))
with open(os.path.join(BASE, "BTC_daily.csv"), "w") as f:
    f.write("Date,Adj Close\n")
    for d, c in rows:
        f.write(f"{d},{c}\n")
print(f"BTC daily: {len(rows)} rows first={rows[0]} last={rows[-1]}")
