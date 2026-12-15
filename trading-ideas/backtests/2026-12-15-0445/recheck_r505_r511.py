"""2026-12-15（claude，0445 PT）原样沿用 2026-12-14-0445/recheck_r438_r443.py，只改输出文件名。
不经 lib/gate 的回归，用 statsmodels 从 returns_<id>.csv 重算全窗口与留出段 alpha t（OLS 与 NW 取小），对照 results json。
频率按 results 的 frequency 字段（monthly: ppy 12、70/30；daily: ppy 252、80/20）。"""
import glob, json, math
import numpy as np, pandas as pd, statsmodels.api as sm
import lib, gate
rf = gate.load_rf_daily(lib.RF_CSV)
rows = []
for f in sorted(glob.glob("returns_r*.csv")):
    name = f[len("returns_"):-4]
    r = json.load(open("results_%s.json" % name))
    ppy, ratio = (12, 0.7) if r["frequency"] == "monthly" else (252, 0.8)
    d = pd.read_csv(f, parse_dates=["date"])
    rfp, _ = gate.rf_for_periods([x.date() for x in d.date], rf)
    sf = "零成本多空" in r.get("notes_impl", "")
    y = d.strategy.values - (0 if sf else np.asarray(rfp)); x = d.spy.values - np.asarray(rfp)

    def tt(yy, xx):
        X = sm.add_constant(xx)
        a = sm.OLS(yy, X).fit()
        b = sm.OLS(yy, X).fit(cov_type="HAC", cov_kwds={"maxlags": int(math.floor(4 * (len(yy) / 100) ** (2 / 9)))})
        return min(a.tvalues[0], b.tvalues[0]), a.params[0] * ppy
    T = len(y); sp = int(ratio * T)
    tf, af = tt(y, x); th, ah = tt(y[sp:], x[sp:])
    rows.append(dict(id=name, t_full=round(tf, 2), t_full_json=round(r["full"]["t_gate"], 2), alpha=round(af * 100, 2),
                     alpha_json=round(r["full"]["alpha_annual"] * 100, 2), t_hold=round(th, 2),
                     t_hold_json=round(r["holdout"]["t_gate"], 2), alpha_hold=round(ah * 100, 2),
                     alpha_hold_json=round(r["holdout"]["alpha_annual"] * 100, 2)))
D = pd.DataFrame(rows); D.to_csv("recheck_r505_r511.csv", index=False); print(D.to_string())
print("t all match:", bool(((D.t_full - D.t_full_json).abs() < 0.02).all() and ((D.t_hold - D.t_hold_json).abs() < 0.02).all()))
