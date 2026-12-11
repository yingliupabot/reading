"""r188：S&P 500 拆股后漂移（Ikenberry, Rankine & Stice 1996）：持有除权日后 252 个交易日内的拆股股，等权月调；
r188b：持有期 756 个交易日（PRE_REGISTER_r188.md §14）。用法：python3 backtest_r188.py [r188|r188b]"""
import sys, os
import numpy as np, pandas as pd
import lib, xs_engine as xe, common_run as cr

VAR = sys.argv[1] if len(sys.argv) > 1 else "r188"
NAME = {"r188": "r188-sp500-stock-split-drift", "r188b": "r188b-sp500-stock-split-drift-3y"}[VAR]
HOLD = 252 if VAR == "r188" else 756

C, mem = xe.load_panel()
idx = C.index
p = pd.read_parquet(lib.PRICES, columns=["date", "ticker", "stock_splits"])
ev = p[(p.stock_splits > 1.01) & (p.date >= "2004-01-01") & (p.date <= "2026-12-10")]
ev = ev[[bool(((mem.ticker == t) & (mem.start <= d) & (mem.end.isna() | (mem.end > d))).any())
         for t, d in zip(ev.ticker, ev.date)]]
ev = ev[ev.ticker.isin(C.columns)]
pos = {d: i for i, d in enumerate(idx)}
ev_pos = [(t, idx.searchsorted(d)) for t, d in zip(ev.ticker, ev.date)]
reb = cr.rebalance_positions(idx)
sizes_all = []


def pick(d):
    names = sorted({t for t, ep in ev_pos if d - HOLD < ep <= d})
    names = [t for t in names if not np.isnan(C[t].iloc[d])]
    sizes_all.append(len(names))
    if not names:
        return None, None
    return names, []


P = xe.run_portfolio(C, reb, pick, long_only=True)
# 空仓月持现金按 RF 计息
rf_d, _ = lib.rf_daily_series(idx)
empty = np.zeros(len(idx), bool)
for k, d in enumerate(reb[:-1]):
    if sizes_all[k] == 0:
        empty[d + 1:reb[k + 1] + 1] = True
P["gross"] = P["gross"] + pd.Series(np.where(empty, rf_d.shift(1).fillna(0).values, 0.0), index=idx)
n_events_window = int(sum(1 for t, ep in ev_pos if pd.Timestamp(cr.START) <= idx[min(ep, len(idx) - 1)] <= pd.Timestamp(cr.END)))
cr.finish(C, P, NAME, VAR, True,
          "等权；持有除权日后 %d 个交易日内的拆股股（stock_splits>1.01、除权日是时点成分），月末调仓；空仓月持现金按 RF；"
          "入场是除权日后第一个月末（不含公告段）；退市/价格中断后收益记 0" % HOLD,
          extra={"events_in_window": n_events_window, "events_total_since_2004": len(ev_pos),
                 "avg_holdings": float(np.mean(sizes_all)), "min_holdings": int(np.min(sizes_all)),
                 "empty_months": int(sum(1 for s in sizes_all if s == 0))})
