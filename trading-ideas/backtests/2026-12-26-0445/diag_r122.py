"""r122 诊断，只报告不判定：仓位、换手、熊市段、分年、各家日内策略相关、别的单边成本。用 recheck_r122.py 的独立实现。"""
import json, os
import numpy as np, pandas as pd
import recheck_r122 as R
H = os.path.dirname(os.path.abspath(__file__)); y = R.keep["t"]; late = R.keep["t_late"]; spy = R.r["SPY"].reindex(y.index)
w = (1 + spy).cumprod(); bear = (w / w.cummax() - 1) <= -0.20; dd = lambda s: float(((1 + s).cumprod() / (1 + s).cumprod().cummax() - 1).min())
f = R.rf.reindex(y.index, method="ffill"); q = R.r["QQQ"].reindex(y.index); out = {}
out["bear_days"] = int(bear.sum()); out["bear_cum_pct"] = round(100 * float((1 + y[bear]).prod() - 1), 2); out["bear_2020"] = [int((bear & (y.index.year == 2020)).sum()), round(100 * float((1 + y[bear & (y.index.year == 2020)]).prod() - 1), 2)]
out["maxdd_pct"] = {"准点": round(100 * dd(y + f), 2), "晚一根": round(100 * dd(late + f), 2)}
out["round_trips_per_year"] = round(R.out["trades"] / 2 / (len(y) / 252), 1); out["traded_days_share"] = round(float((y != 0).mean()), 3)
out["months_negative_share"] = round(float((((1 + y).groupby([y.index.year, y.index.month]).prod() - 1) < 0).mean()), 3)
g0 = R.keep["t_gross"]; out["cost_drag_pp_per_year"] = round(100 * 252 * float((g0 - y).mean()), 2); out["turnover_x_per_year"] = round(out["cost_drag_pp_per_year"] * 100 / R.COST, 0)
out["t_by_cost_bps"] = {str(c): round(min(R.tmin((lambda x: x.reindex(y.index).fillna(0.0).values)(R.run(1, c / 1e4)[0]), R.r[b].reindex(y.index).values - f.values) for b in ("QQQ", "SPY")), 2) for c in (0.6, 0.85, 1.0)}
c = {}
for d, n in (("2026-12-24-0445", "r13-noise-area-nq"), ("2026-12-24-0445", "r914b-qqq-noise-area-vwap-voltarget"), ("2026-12-24-0445", "r94-concretum-atr-breakout-baseline"), ("2026-12-24-0445", "r91-tqqq-5min-orb")):
    g = pd.read_csv(os.path.join(H, "..", d, "returns_%s.csv" % n), index_col=0, parse_dates=True); c[n] = round(float(g["strat"].reindex(y.index).corr(y)), 3)
out["corr"] = c; json.dump(out, open(os.path.join(H, "diag_r122.json"), "w"), ensure_ascii=False, indent=1); print(json.dumps(out, ensure_ascii=False, indent=1))
