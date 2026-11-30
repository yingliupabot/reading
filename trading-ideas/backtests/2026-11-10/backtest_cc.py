"""r14-cc-btceth: BTC/ETH cash-and-carry, always-on (WiseQuant).
Pre-registered in PRE_REGISTER.md. Daily approximation.
Model: capital C. Spot coins (50/50 BTC/ETH) = 75% of C; margin M = 25% of C (cash, 0%);
short perp coins = spot coins (delta-neutral per coin), notional P = 3x M at target.
Daily: spot value moves with prices; short MTM + funding settle into M.
Leverage L = P/M; if L outside [2,5] -> rebalance both legs to target
(spot 75% of C 50/50, short notional 3x M 50/50). Costs 5bps/leg on traded notional.
Funding: sum of 3 daily 8h rates per coin, applied to that coin's short notional.
Spot closes: Yahoo BTC-USD/ETH-USD (Binance API geo-blocked; prices ~identical).
Perp price returns proxied by spot returns (basis ignored, noted).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report

btc = pd.read_csv("BTC-USD_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
eth = pd.read_csv("ETH-USD_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
# funding: daily sum per coin (funding timestamps are UTC calc_time; group by UTC date)
fbtc = pd.read_csv("funding_BTCUSDT.csv")
feth = pd.read_csv("funding_ETHUSDT.csv")
fbtc["time"] = pd.to_datetime(fbtc["time"], utc=True, format="mixed")
feth["time"] = pd.to_datetime(feth["time"], utc=True, format="mixed")
fb = fbtc.groupby(fbtc["time"].dt.date)["last_funding_rate"].sum()
fe = feth.groupby(feth["time"].dt.date)["last_funding_rate"].sum()
fb.index = pd.to_datetime(fb.index)
fe.index = pd.to_datetime(fe.index)
print("funding days BTC:", len(fb), fb.index.min().date(), "->", fb.index.max().date())
print("funding days ETH:", len(fe), fe.index.min().date(), "->", fe.index.max().date())
print("mean funding/8h BTC:", round(float(fbtc["last_funding_rate"].mean()), 6),
      "ETH:", round(float(feth["last_funding_rate"].mean()), 6))

# calendar: Yahoo crypto trading days (7 days/week) intersect funding days
cal = btc.index.intersection(eth.index)
cal = cal[(cal >= "2019-11-01") & (cal <= "2026-10-31")]
cal = cal.intersection(fb.index).intersection(fe.index)
print("calendar days:", len(cal), cal.min().date(), "->", cal.max().date())

C = 1.0
# inception: 2019-11-01 close prices
p0 = {"BTC": float(btc.loc[cal[0]]), "ETH": float(eth.loc[cal[0]])}
spot_coins = {"BTC": 0.375 * C / p0["BTC"], "ETH": 0.375 * C / p0["ETH"]}
short_coins = dict(spot_coins)
M = 0.25 * C
rets = []
rebal = 0
liq_warn = 0
prev_C = C
for i, d in enumerate(cal):
    px = {"BTC": float(btc.loc[d]), "ETH": float(eth.loc[d])}
    if i == 0:
        rets.append((d, 0.0))
        continue
    prev = cal[i - 1]
    pprev = {"BTC": float(btc.loc[prev]), "ETH": float(eth.loc[prev])}
    # MTM: spot value change is in C via coins; short MTM settles into M
    for coin in ("BTC", "ETH"):
        mtm_short = -short_coins[coin] * (px[coin] - pprev[coin])
        fund = short_coins[coin] * px[coin] * (fb.loc[d] if coin == "BTC" else fe.loc[d])
        M += mtm_short + fund
    spot_val = sum(spot_coins[c] * px[c] for c in ("BTC", "ETH"))
    P = sum(short_coins[c] * px[c] for c in ("BTC", "ETH"))
    C = spot_val + M
    if M <= 0:
        liq_warn += 1
        print("LIQUIDATION warning", d.date(), "M=", M)
        break
    L = P / M
    if L < 2.0 or L > 5.0:
        # rebalance to target: spot 75% of C 50/50, short notional 3x M' (M'=25% C) 50/50
        Mt = 0.25 * C
        cost = 0.0
        new_spot = {}
        new_short = {}
        for coin in ("BTC", "ETH"):
            tgt_spot_val = 0.375 * C
            tgt_short_val = 0.375 * C
            new_spot[coin] = tgt_spot_val / px[coin]
            new_short[coin] = tgt_short_val / px[coin]
            cost += abs(new_spot[coin] - spot_coins[coin]) * px[coin] * 0.0005
            cost += abs(new_short[coin] - short_coins[coin]) * px[coin] * 0.0005
        spot_coins, short_coins = new_spot, new_short
        M = Mt
        C = C - cost
        rebal += 1
    rets.append((d, C / prev_C - 1))
    prev_C = C

print("rebalances:", rebal, "| liq warnings:", liq_warn, "| final C:", round(C, 4))
ret = pd.Series([r for _, r in rets], index=[d for d, _ in rets]).dropna()
print("n days:", len(ret))
# SPY baseline over same window (daily, 7-day crypto calendar vs 5-day SPY: use SPY
# daily returns reindexed to crypto calendar, ffill 0 on non-trading days)
spy = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
spy_r = spy.pct_change().reindex(ret.index).fillna(0.0)
# NOTE: for the bear segment pass RAW SPY prices (5-day calendar) so lib.report
# intersects bear days with SPY trading days only (prior-rounds convention);
# passing ffilled crypto-calendar prices would add weekend zero-SPY days.
out = report("r14-cc-btceth", ret, ret, 365, spy, spy_r, rebal,
             "2020-01->2026-10")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_cc.json", "w"), indent=2, ensure_ascii=False)
