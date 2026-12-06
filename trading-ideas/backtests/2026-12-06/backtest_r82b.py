"""r82b rescue variant: same signal/state machine as r82, bear leg TLT/IEF instead of TLT/TLH.
Rules frozen in PRE_REGISTER_r82b.md. Reuses backtest_r82.py logic via import-free copy with BEAR changed."""
import os
import re
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'backtest_r82.py')).read()
src = src.replace("holdings = ['SPY', 'QQQ'] if st else ['TLT', 'TLH']",
                  "holdings = ['SPY', 'QQQ'] if st else ['TLT', 'IEF']")
src = src.replace("TICKERS = ['SPY', 'QQQ', 'TLT', 'TLH', 'GLD', 'SLV', 'XLU', 'XLI', 'DBB', 'UUP']",
                  "TICKERS = ['SPY', 'QQQ', 'TLT', 'TLH', 'GLD', 'SLV', 'XLU', 'XLI', 'DBB', 'UUP', 'IEF']")
src = src.replace("r82_strategy_daily.csv", "r82b_strategy_daily.csv")
src = src.replace("r82_spy_daily.csv", "r82b_spy_daily.csv")
src = src.replace("results_r82.json", "results_r82b.json")
src = src.replace("switches_r82.json", "switches_r82b.json")
src = src.replace("r82 'In and Out'", "r82b 'In and Out' rescue (bear leg TLT/IEF)")
exec(compile(src, 'backtest_r82b', 'exec'))
