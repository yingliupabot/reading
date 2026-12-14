"""Batch3 2026-12-14: r357 SY mispricing combo rescue (MGMT+PERF)/2.
PRE_REGISTER_batch3.md."""
import os
import numpy as np, pandas as pd
from common_bt import *
from backtest_batch1 import fetch_m4d

def main():
    panel = load_panel(["SPY"])
    spy_d = panel["SPY"].pct_change()
    m4 = fetch_m4d()
    s = ((m4["MGMT"] + m4["PERF"]) / 2).loc["2006-01-01":"2016-12-31"]
    spy = spy_d.reindex(s.index)
    ok = spy.notna() & s.notna()
    s, spy = s[ok], spy[ok]
    print("combo", len(s), s.index[0].date(), s.index[-1].date(),
          "corr MGMT/PERF %.3f" % m4.loc[s.index, "MGMT"].corr(m4.loc[s.index, "PERF"]))
    bear = bear_mask_daily(panel["SPY"], s.index)
    outs = {bps: s - drag / 21.0 - 0.005 / 252.0
            for bps, drag in ((5, 0.0010), (10, 0.0020), (20, 0.0040))}
    out = run_gate(outs[5], spy, freq="D", self_financing=True, turnover_per_year=24.0,
                   strat_by_cost={10: outs[10], 20: outs[20]}, has_short=True, bear=bear)
    out = add_bear(out, outs[5], spy, bear)
    print("r357 SY combo"); summarize(out)
    write_results("results_r357.json", out,
                  {"id": "r357", "factor": "(MGMT+PERF)/2", "n_days": int(len(s)),
                   "trades_legs": 264, "rescue_of": ["r339", "r340"],
                   "source_file": "M4d.csv (Wharton SY official daily)"})

if __name__ == "__main__":
    main()
