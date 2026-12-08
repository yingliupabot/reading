"""独立复核：不用 gate.py，用 statsmodels OLS + HAC（Newey-West，Bartlett 核，同样的滞后阶数）重算 r111、r116 的 alpha 与 t。
序列从 backtest 脚本同样的规则重建（复用 lib 的数据与引擎，回归部分独立）。"""
import math, numpy as np, pandas as pd, statsmodels.api as sm, json, runpy, io, contextlib
import lib
res = {}
for name in ["r111-accelerating-dual-momentum", "r116-risk-parity-trend-8"]:
    j = json.load(open("results_%s.json" % name))
    res[name] = {"gate_t_ols": j["full"]["t_ols"], "gate_t_nw": j["full"]["t_nw"], "gate_alpha_annual": j["full"]["alpha_annual"]}
# 重建序列
import importlib, sys
captured = {}
orig = lib.evaluate
def spy_eval(port_d, spy_d, closes, start, end, freq, name, **kw):
    captured[name] = (port_d.loc[start:end], spy_d.loc[start:end])
    return orig(port_d, spy_d, closes, start, end, freq, name, **kw)
lib.evaluate = spy_eval
lib.write = lambda *a, **k: None
with contextlib.redirect_stdout(io.StringIO()):
    runpy.run_path("backtest_r111.py"); runpy.run_path("backtest_r111b_r115_r116.py")
rf = lib.gate.load_rf_daily(lib.RF_CSV)
for name in res:
    p, s = captured[name]
    pm = lib.to_monthly(p); sm_ = lib.to_monthly(s)
    idx = p.index; last = pd.Series(idx, index=idx).groupby(idx.to_period("M")).last()
    rfp, _ = lib.gate.rf_for_periods([d.date() for d in last], rf)
    y = pm.values - rfp; x = sm_.values - rfp
    X = sm.add_constant(x); L = int(math.floor(4 * (len(y) / 100) ** (2 / 9)))
    o = sm.OLS(y, X).fit(); h = sm.OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": L, "use_correction": False})
    res[name].update({"sm_t_ols": float(o.tvalues[0]), "sm_t_nw": float(h.tvalues[0]), "sm_alpha_annual": float(o.params[0] * 12)})
print(json.dumps(res, indent=1))
json.dump(res, open("recheck_statsmodels.json", "w"), indent=1)
