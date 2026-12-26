"""Batch4: single-ETF long holds PEY/PKW/USMV (index methodology proxies)."""
import pandas as pd
import judge_bt, yahoo_fetch
spy = yahoo_fetch.fetch("SPY")["Close"]
for name, t, pub, start in [("nasdaq-dividend-achievers50-pey", "PEY", "2005-11-05", "2006-01-01"),
                            ("nasdaq-buyback-achievers-pkw", "PKW", "2006-12-01", "2007-01-01"),
                            ("msci-usa-minvol-usmv", "USMV", "2008-05-30", "2011-11-01")]:
    rows = {pd.Timestamp(d): {t: 1.0} for d in judge_bt.month_ends(spy.index)
            if pd.Timestamp(d) >= pd.Timestamp(start)}
    judge_bt.run(name, pd.DataFrame(rows).T, pub, frequency="月频", window_start=start)
