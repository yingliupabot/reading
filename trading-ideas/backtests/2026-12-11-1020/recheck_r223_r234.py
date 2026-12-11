"""不经 lib/gate，用 statsmodels 从 returns_<id>.csv 重算全窗口与留出段 alpha t（OLS 与 NW 取小），对照 results json。"""
import glob, json, math
import numpy as np, pandas as pd, statsmodels.api as sm
import lib, gate
rf = gate.load_rf_daily(lib.RF_CSV)
rows = []
for f in sorted(glob.glob("returns_r2*.csv")):
    name = f[len("returns_"):-4]
    r = json.load(open("results_%s.json" % name))
    d = pd.read_csv(f, parse_dates=["date"])
    rfp, _ = gate.rf_for_periods([x.date() for x in d.date], rf)
    sf = "零成本多空" in r.get("notes_impl", "")
    y = d.strategy.values - (0 if sf else np.asarray(rfp)); x = d.spy.values - np.asarray(rfp)
    T = len(y); lag = int(math.floor(4 * (T / 100) ** (2 / 9)))
    def tt(yy, xx):
        X = sm.add_constant(xx)
        a = sm.OLS(yy, X).fit(); b = sm.OLS(yy, X).fit(cov_type="HAC", cov_kwds={"maxlags": int(math.floor(4 * (len(yy) / 100) ** (2 / 9)))})
        return min(a.tvalues[0], b.tvalues[0]), a.params[0] * 12
    tf, af = tt(y, x); sp = int(0.7 * T); th, ah = tt(y[sp:], x[sp:])
    rows.append(dict(id=name, t_full=round(tf, 2), t_full_json=round(r["full"]["t_gate"], 2), alpha=round(af * 100, 2),
                     alpha_json=round(r["full"]["alpha_annual"] * 100, 2), t_hold=round(th, 2), alpha_hold=round(ah * 100, 2),
                     alpha_hold_json=round(r["holdout"]["alpha_annual"] * 100, 2)))
D = pd.DataFrame(rows); D.to_csv("recheck_r223_r234.csv", index=False); print(D.to_string())
print("all match:", bool(((D.t_full - D.t_full_json).abs() < 0.02).all() and ((D.alpha - D.alpha_json).abs() < 0.05).all()))
