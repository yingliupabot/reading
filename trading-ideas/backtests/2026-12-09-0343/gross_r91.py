"""One-off driver: r91 gross (0bps) run for cost-drag arithmetic. Not part of the
verdict; results saved as results_r91_gross.json alongside results_r91.json."""
import os, sys, json
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest_r91 as b

df = b.load_intraday()
panel = b.load_panel(["QQQ", "SPY"], "2016-11-28", "2026-12-09", "panel_qqq_spy_daily.csv")
panel = panel.dropna(how="all")
qqq_close = panel["QQQ"].dropna()
spy_close = panel["SPY"].dropna()
days, pnl0, trades0 = b.run_orb(df, 0.0)
q_dates = [d.date() for d in qqq_close.index]
assert q_dates == days
qqq_ret = qqq_close.pct_change().fillna(0.0).values
spy_ret = spy_close.pct_change().fillna(0.0).values
strat0 = qqq_ret + pnl0
n = len(days)
split = int(0.8 * n)
peak = spy_close.cummax()
bear = (spy_close / peak - 1.0 <= -0.20).values
out = b.run_gate(strat0, spy_ret, days, split, bear_mask=bear, periods_per_year=252)
out["strategy"] = "r91 TQQQ 5-min ORB selected (Aziz & Zarattini SSRN 7778440) + QQQ hold"
out["trades"] = {"orb_trades": len(trades0)}
b.write_results("results_r91_gross.json", out)
np.save(os.path.join(b.WORK, "strat_r91_gross.npy"), strat0)
print("gross t %.2f alpha %.2f%%/yr | Sharpe full %.3f vs SPY %.3f | CAGR %.2f%% | trades %d" % (
    out["full"]["t_gate"], out["full"]["alpha_annual"] * 100,
    out["segments"]["full"]["sharpe"], out["segments"]["full"]["spy_sharpe"],
    out["annualized"]["strategy"] * 100, len(trades0)))
print("holdout alpha %.2f%% t %.2f | cum %.2f%%" % (
    out["holdout"]["alpha_annual"] * 100, out["holdout"]["t_gate"],
    out["cumulative"]["strategy_total"] * 100))
# cost drag: mean daily (gross - net) * 252, using saved 5bps strat
strat5 = np.load(os.path.join(b.WORK, "strat_r91.npy"))
print("cost drag r91: %.2f%%/yr (mean daily %.4f%% * 252)" % (
    (strat0.mean() - strat5.mean()) * 252 * 100, (strat0.mean() - strat5.mean()) * 100))
