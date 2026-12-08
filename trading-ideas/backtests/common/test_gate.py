"""gate.py 自检：(1) 合成数据上和手算公式对一下；(2) r76 SmileSlope 用 rf=0 复现 2026-12-07 报过的 t=7.07。
r76 那段要本机数据（_work/ 下的 OSAP parquet 和 SPY 月收益），没有就跳过。"""
import numpy as np, os, sys, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gate
rng = np.random.default_rng(0)
n = 4000
x = rng.normal(0.0004, 0.01, n); y = 0.0003 + 0.5 * x + rng.normal(0, 0.005, n)
a = gate.alpha_test(y, x, None, 252)
# 对照：np.polyfit + 手算标准误
b1, b0 = np.polyfit(x, y, 1); e = y - b0 - b1 * x
se = np.sqrt(e @ e / (n - 2) * (1 / n + x.mean() ** 2 / ((x - x.mean()) ** 2).sum()))
assert abs(a["t_ols"] - b0 / se) < 1e-9 and abs(a["beta"] - b1) < 1e-9, a
assert abs(a["t_nw"] - a["t_ols"]) / a["t_ols"] < 0.15  # iid 噪声下两者应接近
# 自相关噪声：NW 的 t 应明显小于 OLS
u = np.zeros(n); eps = rng.normal(0, 0.005, n)
for i in range(1, n): u[i] = 0.6 * u[i - 1] + eps[i]
a2 = gate.alpha_test(0.0003 + 0.5 * x + u, x, None, 252)
assert a2["t_nw"] < a2["t_ols"] * 0.75, a2
print("synthetic OK", round(a["t_ols"], 3), round(a["t_nw"], 3), "| AR(1):", round(a2["t_ols"], 3), round(a2["t_nw"], 3))
W = os.environ.get("R76_WORK")
if W:
    import pandas as pd
    df = pd.read_parquet(os.path.join(W, "PredictorLSretWide.parquet"), columns=["date", "SmileSlope"])
    df["date"] = pd.to_datetime(df["date"]); df = df.dropna().sort_values("date")
    w = df[(df["date"] >= "2006-01-01") & (df["date"] <= "2023-01-31")].copy()
    w["ym"] = w["date"].dt.strftime("%Y-%m")
    spy = pd.read_csv(os.path.join(W, "r76", "spy_mo_r76.csv"))
    m = w.merge(spy, on="ym"); assert len(m) == 205, len(m)
    s = m["SmileSlope"].values / 100 - 0.001
    r0 = gate.alpha_test(s, m["spy_ret"].values, None, 12)
    print("r76 rf=0: t_ols %.2f t_nw %.2f beta %.3f corr %.3f" % (r0["t_ols"], r0["t_nw"], r0["beta"], r0["corr"]))
    assert abs(r0["t_ols"] - 7.07) < 0.02, r0
    rf = gate.load_rf_daily(os.environ.get("RF_CACHE"))
    ends = [(d + pd.offsets.MonthEnd(0)).date() for d in m["date"]]
    rfp, filled = gate.rf_for_periods(ends, rf)
    print("rf 年化均值 %.2f%%，补值期数 %d" % (rfp.mean() * 12 * 100, filled))
    # 多空组合本身是零成本的，不扣 rf；只把 SPY 换成超额收益
    out = gate.alpha_test(s + rfp, m["spy_ret"].values, rfp, 12)
    ev = gate.evaluate(s, m["spy_ret"].values, rfp, 164, 12, self_financing=True)
    assert ev["tier"] == "win" and abs(ev["full"]["t_ols"] - out["t_ols"]) < 1e-9, ev
    print("r76 evaluate:", ev["tier"], ev["reason"], "| 留出段 alpha 年化 %.2f%%" % (ev["holdout"]["alpha_annual"] * 100))
    k = gate.evaluate(m["spy_ret"].values, m["spy_ret"].values * 1.0 + 0, rfp, 164, 12)  # SPY 自己：alpha 应为 0
    assert k["tier"] == "killed" and abs(k["full"]["alpha_annual"]) < 1e-9, k
    print("r76 SPY 取超额: t_ols %.2f t_nw %.2f alpha 年化 %.2f%%" % (out["t_ols"], out["t_nw"], out["alpha_annual"] * 100))
print("ALL OK")
