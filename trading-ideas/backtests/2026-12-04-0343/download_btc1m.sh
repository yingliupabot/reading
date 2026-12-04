#!/bin/bash
# Binance BTCUSDT 1m daily zips, 2017-08-17 -> 2026-12-03. Resume-safe: skip existing non-empty files.
OUT="${1:-_work/btc1m}"  # pass a dir, or run from the round folder so _work/btc1m exists
cd "$OUT" || exit 1
seq_dates() { python3 -c "
import datetime
d=datetime.date(2017,8,17); end=datetime.date(2026,12,3)
while d<=end:
    print(d.isoformat()); d+=datetime.timedelta(days=1)
"; }
seq_dates | xargs -P 6 -I{} sh -c '
f="BTCUSDT-1m-{}.zip"
[ -s "$f" ] || curl -s -m 60 -o "$f.tmp" "https://data.binance.vision/data/spot/daily/klines/BTCUSDT/1m/$f" && [ -s "$f.tmp" ] && mv "$f.tmp" "$f" || rm -f "$f.tmp"
'
echo "DONE: $(ls BTCUSDT-1m-*.zip 2>/dev/null | wc -l) zips in $OUT"
