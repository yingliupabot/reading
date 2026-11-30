import requests, zipfile, io, os
import pandas as pd
base = "https://data.binance.vision/data/futures/um/monthly/fundingRate/{sym}/{sym}-fundingRate-{ym}.zip"
frames = {}
for sym in ["BTCUSDT", "ETHUSDT"]:
    rows = []
    for y in range(2019, 2027):
        for m in range(1, 13):
            if (y, m) < (2019, 11) or (y, m) > (2026, 10):
                continue
            ym = f"{y:04d}-{m:02d}"
            url = base.format(sym=sym, ym=ym)
            try:
                r = requests.get(url, timeout=30)
                if r.status_code != 200:
                    print(sym, ym, "HTTP", r.status_code); continue
                z = zipfile.ZipFile(io.BytesIO(r.content))
                name = z.namelist()[0]
                df = pd.read_csv(io.BytesIO(z.read(name)))
                rows.append(df)
            except Exception as e:
                print(sym, ym, "ERR", repr(e)[:100])
    allf = pd.concat(rows)
    allf["time"] = pd.to_datetime(allf["calc_time"], unit="ms", utc=True)
    allf = allf.sort_values("time")
    allf.to_csv(f"funding_{sym}.csv", index=False)
    print(sym, len(allf), allf["time"].min(), "->", allf["time"].max())
