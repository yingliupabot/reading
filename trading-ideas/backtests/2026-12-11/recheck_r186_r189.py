"""2026-12-11（claude）独立复核：不 import lib.py / gate.py，只读 returns_<id>.csv 和本机 RF 文件，
用 statsmodels 重算全窗口与留出段（70/30，int 向下取整）alpha 的 OLS / NW t，对照 results_<id>.json。"""
import json, glob, os, math
import numpy as np, pandas as pd, statsmodels.api as sm

W = os.environ.get("WORK", "_work")
rf = pd.read_csv(os.path.join(W, "rf_daily_hybrid.csv"), skiprows=2, header=None, names=["d", "a", "b", "c", "rf"])
rf["d"] = pd.to_datetime(rf.d.astype(str)); rf = rf.set_index("d").rf / 100


def tstats(y, x):
    X = sm.add_constant(x)
    o = sm.OLS(y, X).fit()
    lag = int(math.floor(4 * (len(y) / 100) ** (2 / 9)))
    n = sm.OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": lag})
    return o.params[0] * 12, o.tvalues[0], n.tvalues[0]


rows = []
for f in sorted(glob.glob("returns_r18*.csv")):
    name = f[8:-4]
    r = pd.read_csv(f, parse_dates=["date"])
    res = json.load(open("results_%s.json" % name))
    per = r.date.dt.to_period("M")
    rfm = (1 + rf).groupby(rf.index.to_period("M")).prod() - 1
    rm = rfm.reindex(per).values
    ys = r.strategy.values - (0 if res.get("self_financing") else rm)
    xs = r.spy.values - rm
    sp = int(0.7 * len(r))
    a, to, tn = tstats(ys, xs)
    ah, toh, tnh = tstats(ys[sp:], xs[sp:])
    rows.append((name, round(a * 100, 2), round(min(to, tn, key=abs) if False else min(to, tn), 2),
                 round(res["full"]["t_gate"], 2), round(ah * 100, 2), round(min(toh, tnh), 2), round(res["holdout"]["t_gate"], 2)))
out = pd.DataFrame(rows, columns=["id", "alpha_ann_pct", "t_min_recheck", "t_gate_json", "holdout_alpha_pct", "holdout_t_recheck", "holdout_t_json"])
print(out.to_string(index=False))
out.to_csv("recheck_r186_r189.csv", index=False)
