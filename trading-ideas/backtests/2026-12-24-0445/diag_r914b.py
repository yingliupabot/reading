"""r914b 只报告、不判定的诊断：分年、集中度、多空、不同成本。用法：WORK=... python3 diag_r914b.py"""
import backtest_batch1_retest as b1, backtest_batch2 as b2
from backtest_batch1_retest import *
B = {"QQQ": bars("QQQ")}; D = {"QQQ": by_day(B["QQQ"])}; b1.B = b2.B = B; b1.D = b2.D = D
f = b2.noise("QQQ", True); idx, q, s, rf = grid(B["QQQ"]); a = idx.searchsorted(pd.Timestamp("2016-12-19")); out = {}
c = cost("QQQ", B["QQQ"]); r, n, h = f(c, 0); r1 = f(1.0 + c, 0)[0]; z = f(0.0, 0)[0]; y = r.values[a:]; yrs = len(y) / 252
sr = lambda x: float((x - rf[a:]).mean() / (x - rf[a:]).std(ddof=1) * 252 ** .5)
T = lambda x, m=slice(None): gate.alpha_test(x[m], q[a:][m], rf[a:][m])["t_gate"]
srt = np.sort(y)[::-1]; e = y - rf[a:]
out["per_year"] = {int(k): [round(total(v), 4), round(total(pd.Series(q, index=idx)[a:][v.index]), 4)] for k, v in r[a:].groupby(idx[a:].year)}
out["round_trips_per_year"] = n / 2 / yrs
out["cost_drag_ann"] = float((z.values[a:] - y).mean() * 252); out["traded_notional_per_year"] = out["cost_drag_ann"] / (c / 1e4)
out["sharpe_excess"] = sr(y); out["t_if_cost_plus_1bp"] = T(r1.values[a:]); out["sharpe_if_cost_plus_1bp"] = sr(r1.values[a:])
out["best20_days_share_of_excess_pnl"] = float(np.sort(e)[::-1][:20].sum() / e.sum()); m = y < srt[19]; out["t_without_best20"] = T(y, m)
out["halves_t"] = [T(y, slice(0, len(y) // 2)), T(y, slice(len(y) // 2, None))]
out["max_dd"] = gate.max_drawdown(y); out["max_dd_late"] = gate.max_drawdown(f(c, 1)[0].values[a:]); out["worst_day"] = float(y.min())
out["ann_vol"] = float(y.std() * 252 ** .5); out["corr_qqq"] = float(np.corrcoef(y, q[a:])[0, 1]); out["cost_bps"] = c
r13 = pd.read_csv(os.path.join(HERE, "returns_r13-noise-area-nq.csv"), index_col=0)["strat"].values; r94 = pd.read_csv(os.path.join(HERE, "returns_r94-concretum-atr-breakout-baseline.csv"), index_col=0)["strat"].values
r14 = pd.read_csv(os.path.join(HERE, "returns_r914-spy-noise-area-vwap-voltarget.csv"), index_col=0)["strat"].values
out["corr_with"] = {k: float(np.corrcoef(y[-len(v):], v[-len(y):])[0, 1]) for k, v in (("r13", r13), ("r94", r94), ("r914", r14))}
json.dump(out, open(os.path.join(HERE, "diag_r914b.json"), "w"), ensure_ascii=False, indent=1); print(json.dumps(out, ensure_ascii=False, indent=1))
