"""2026-11-05 round backtest: r10-btc-eth-relmom (63d) + rescue r10-btc-eth-relmom-126d.
Pre-registered in SUPPLEMENT_PRE_REGISTER_2.md and SUPPLEMENT_PRE_REGISTER_3.md.
Daily relative momentum, winner-take-all long-only, BTC vs ETH.
Crypto daily returns occur 365 days/yr -> strategy Sharpe uses sqrt(365); SPY sqrt(252).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import *

btc = load_daily("BTC-USD")
eth = load_daily("ETH-USD")
idx = btc.index.intersection(eth.index)
btc, eth = btc.loc[idx], eth.loc[idx]
rb, re_ = btc.pct_change(), eth.pct_change()
spy_px = load_daily("SPY")

def run(lb, tag):
    tb = btc / btc.shift(lb) - 1
    te = eth / eth.shift(lb) - 1
    hold_btc = tb > te
    days = idx[(idx >= "2017-11-09") & (idx <= "2026-10-31")]
    days = days[lb:]
    rets, legs, switches = {}, 0, 0
    prev = None
    for d in days:
        cur = bool(hold_btc.loc[d])
        if prev is None:
            legs += 1
            r = (rb.loc[d] if cur else re_.loc[d]) - COST
        elif cur != prev:
            switches += 1
            legs += 2
            r = (rb.loc[d] if cur else re_.loc[d]) - COST
        else:
            r = rb.loc[d] if cur else re_.loc[d]
        rets[d] = r
        prev = cur
    daily = pd.Series(rets).sort_index()
    spy_d = spy_px.pct_change().loc[daily.index[0]:daily.index[-1]]
    rep = report(tag, daily, daily, 252, spy_px.loc[daily.index[0]:daily.index[-1]],
                 spy_d, legs, f"{daily.index[0].date()}→{daily.index[-1].date()}",
                 strat_freq=365, spy_freq=252)
    rep["detail"] = {"switches": int(switches), "lookback_days": lb,
                     "pct_days_btc": float(hold_btc.loc[daily.index].mean())}
    btc_bh = rb.loc[daily.index[0]:daily.index[-1]]
    rep["reference_btc_buyhold"] = {"sharpe": sharpe(btc_bh, 365), "cum": cumret(btc_bh),
                                    "maxdd": maxdd(btc_bh)}
    return rep

R = {}
for lb, tag in [(63, "r10-btc-eth-relmom"), (126, "r10-btc-eth-relmom-126d")]:
    R[tag] = run(lb, tag)
    print("=" * 70)
    print(json.dumps(R[tag], indent=1, default=str))
json.dump(R, open("results_crypto.json", "w"), indent=1, default=str)
