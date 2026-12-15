"""r364 Defense First：用主回测的同一套代码（common_bt / monthly_panel / gate / factors）重跑，
导出逐月序列 monthly_r364.csv，并断言与 results_r364.json 一致。
只重跑主回测算过的东西，不改规则。运行位置：trading-ideas/backtests/2026-12-14/ 的代码在 BT 目录下。
用法：python series_r364.py <BT 目录>   （BT 目录默认 _work/backtests-2026-12-14）
"""
import json, os, sys
import numpy as np, pandas as pd
BT = sys.argv[1] if len(sys.argv) > 1 else "_work/backtests-2026-12-14"
sys.path.insert(0, BT)
from common_bt import *            # noqa  主回测共用 harness（会带进它自己的 HERE/WORK）
from monthly_panel import panel    # noqa
HERE = os.path.dirname(os.path.abspath(__file__))   # 输出写在本脚本旁边

cols = ["TLT", "GLD", "DBC", "UUP"]
p = panel(cols + ["BIL", "SPY"])
rets = p.pct_change()
sc = sum((p[cols + ["BIL"]] / p[cols + ["BIL"]].shift(n) - 1) for n in (1, 3, 6, 12)) / 4
w = pd.DataFrame(0.0, index=p.index, columns=cols + ["SPY"])
slots = [0.4, 0.3, 0.2, 0.1]
for m in sc.index:
    s = sc.loc[m]
    if s.isna().any(): continue
    ranked = s[cols].sort_values(ascending=False)
    for (c, _), slot in zip(ranked.items(), slots):
        if s[c] < s["BIL"]: w.loc[m, "SPY"] += slot
        else: w.loc[m, c] += slot
w = w[w.sum(axis=1) > 0]
spy_m = rets["SPY"]
months = [m + 1 for m in w.index if (m + 1) in rets.index and (m + 1) >= pd.Period("2006-01", "M")]
wd = w.loc[[m - 1 for m in months]]
R = rets.reindex(months)
dw = wd.diff().abs(); dw.iloc[0] = wd.iloc[0].abs()
gross = pd.Series(0.0, index=months)
for c in wd.columns: gross = gross + wd[c].values * R[c].fillna(0).values
cu = dw.sum(axis=1).values
net = {b: gross.values - cu * b / 10000.0 for b in (5, 10, 20)}
loaded = factors.load_factors("M", cache_dir=WORK)
fac, filled = factors.factors_for_periods([q.end_time.date() for q in months], loaded)
bear = bear_mask_monthly(load_panel(["SPY"])["SPY"], [q.end_time for q in months])
out = pd.DataFrame({"month": [str(m) for m in months], "signal_month": [str(m - 1) for m in months],
                    "strat_gross": gross.values, "strat_net_5bps": net[5], "strat_net_10bps": net[10],
                    "strat_net_20bps": net[20], "spy": spy_m.reindex(months).values, "rf": fac["RF"],
                    "turnover_oneway": cu, "bear": bear.astype(int)})
for c in wd.columns: out["w_" + c] = wd[c].values
for c in cols + ["BIL", "SPY"]: out["ret_" + c] = R[c].values
for k in factors.FACTOR_NAMES: out["ff_" + k] = fac[k]
sig = sc.loc[[m - 1 for m in months]]
for c in cols + ["BIL"]: out["mom_" + c] = sig[c].values
out.to_csv(os.path.join(HERE, "monthly_r364.csv"), index=False, float_format="%.10g")

# ---- 对账：与 results_r364.json 逐项比 ----
res = json.load(open(os.path.join(BT, "results_r364.json")))
s5, spy = net[5], out["spy"].values
cum = lambda r: float(np.prod(1 + r) - 1)
mdd = lambda r: float(gate.max_drawdown(r))
chk = {
 "n": (len(months), res["window"]["n_periods"]),
 "cum_strat": (cum(s5), res["cumulative"]["strategy_total"]),
 "cum_spy": (cum(spy), res["cumulative"]["spy_total"]),
 "mdd_strat": (mdd(s5), res["max_drawdown"]["strategy"]),
 "mdd_spy": (mdd(spy), res["max_drawdown"]["spy"]),
 "sharpe_full": (float(gate.sharpe(s5, 12)), res["segments"]["full"]["sharpe"]),
 "sharpe_spy": (float(gate.sharpe(spy, 12)), res["segments"]["full"]["spy_sharpe"]),
 "bear_n": (int(bear.sum()), res["segments"]["bear"]["n"]),
 "turnover": (float(dw.sum().sum() / (len(months) / 12)), res["turnover_per_year"]),
 "legs": (int((dw > 0.01).sum().sum()), res["meta"]["trades_legs"]),
 "rf_filled": (int(filled), res["rf_periods_filled"]),
}
ok = True
for k, (a, b) in chk.items():
    good = abs(a - b) < 1e-9
    ok &= good; print("%-12s %.10f  %.10f  %s" % (k, a, b, "OK" if good else "MISMATCH"))
print("first/last month", months[0], months[-1], "| ALL OK" if ok else "| MISMATCH")
json.dump({k: {"rerun": a, "results_json": b, "match": bool(abs(a - b) < 1e-9)} for k, (a, b) in chk.items()},
          open(os.path.join(HERE, "reconcile_r364.json"), "w"), indent=1)
assert ok, "重跑与 results_r364.json 对不上"
