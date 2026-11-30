import urllib.request, json

def test(name, url):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read()
        print(name, 'OK, bytes:', len(body), body[:150])
    except Exception as e:
        print(name, 'FAIL:', type(e).__name__, str(e)[:200])

# Kraken OHLC: BTC/USD 4h (interval=240), since 2022-01-01
test('Kraken BTCUSD 240m since 2022-01',
     'https://api.kraken.com/0/public/OHLC?pair=XBTUSD&interval=240&since=1640995200')
# Coinbase Exchange candles BTC-USD daily granularity 14400 (4h)
test('Coinbase BTC-USD 4h candles',
     'https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=14400&start=2022-01-01T00:00:00Z&end=2022-01-10T00:00:00Z')
# OKX candles BTC-USDT 4H
test('OKX BTC-USDT 4H',
     'https://www.okx.com/api/v5/market/candles?instId=BTC-USDT&bar=4H&limit=5')
# CoinGecko top coins by market cap (for universe definition)
test('CoinGecko markets top 100',
     'https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=5&page=1')
