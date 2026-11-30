"""r5-gasoline-discretionary 强制前置 gate：lead-lag 回归。

动手前定死的 gate（catalog 注记：gate 不过直接杀）：
  主检验：过去 12 周汽油价格 % 变化 -> 未来 4 周 XLY-XLP 相对收益（周收益差之和）。
  副检验：过去 4 周 -> 未来 1 周；过去 8 周 -> 未来 4 周。
   claim 方向：汽油跌 -> XLY 相对走强，故回归系数应为负。
  gate 通过条件：主检验系数为负且 p<0.05，且至少一个副检验同号；
    否则直接 killed，不进入完整回测。
  数据：FRED GASREGW（周度，1990-08-20 起，fredgraph.csv 全量可拉，与 BAML 不同，
    无 3 年限流）；XLY/XLP yfinance auto_adjust 日线，转周度（周五收盘）。
  对齐：汽油周观测归入当周周五；周收益 = 周五收盘环比。
  样本：XLY/XLP 上市起（1998-12 起）-> 2026-10，含 2008、2020、2022。
  统计：OLS，常规标准误；另报相关系数与 R2。周收益差非 iid，此处为 gate 筛查，
    通过后完整回测仍需 HAC / 分段验证，不以此单回归定 win。
"""
import json
import numpy as np
import pandas as pd
import yfinance as yf
from pathlib import Path
from scipy import stats

HERE = Path(__file__).parent
gas = pd.read_csv(HERE / "GASREGW.csv", parse_dates=["observation_date"]).set_index("observation_date").sort_index()["GASREGW"]
px = yf.download(["XLY", "XLP"], start="1998-01-01", end="2026-11-01", auto_adjust=True, progress=False)["Close"]
px = px.dropna()
px.to_csv(HERE / "prices_daily.csv")
# weekly Friday closes
wk_px = px.resample("W-FRI").last().dropna()
# gasoline: last obs in each W-FRI week
wk_gas = gas.resample("W-FRI").last().dropna()
df = pd.DataFrame({"gas": wk_gas}).join(wk_px, how="inner")
df["rXLY"] = df["XLY"].pct_change()
df["rXLP"] = df["XLP"].pct_change()
df["rel"] = df["rXLY"] - df["rXLP"]
for k in (4, 8, 12):
    df[f"gas_chg_{k}w"] = df["gas"].pct_change(k)
cs = df["rel"].cumsum()
for h in (1, 4):
    # sum of rel[t+1 .. t+h] = S[t+h] - S[t]
    df[f"rel_fwd_{h}w"] = cs.shift(-h) - cs

def ols(x, y):
    d = pd.DataFrame({"x": x, "y": y}).dropna()
    X = np.column_stack([np.ones(len(d)), d["x"].values])
    beta, *_ = np.linalg.lstsq(X, d["y"].values, rcond=None)
    resid = d["y"].values - X @ beta
    dof = len(d) - 2
    s2 = (resid ** 2).sum() / dof
    se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
    t = beta / se
    p = 2 * (1 - stats.t.cdf(np.abs(t), dof))
    return {"n": int(len(d)), "alpha": round(float(beta[0]), 5), "beta": round(float(beta[1]), 5),
            "se_beta": round(float(se[1]), 5), "t_beta": round(float(t[1]), 3),
            "p_beta": round(float(p[1]), 4), "corr": round(float(d["x"].corr(d["y"])), 4),
            "R2": round(float(1 - (resid ** 2).sum() / ((d["y"] - d["y"].mean()) ** 2).sum()), 4)}

tests = {
    "primary_12w_to_fwd4w": ols(df["gas_chg_12w"], df["rel_fwd_4w"]),
    "secondary_4w_to_fwd1w": ols(df["gas_chg_4w"], df["rel_fwd_1w"]),
    "secondary_8w_to_fwd4w": ols(df["gas_chg_8w"], df["rel_fwd_4w"]),
    "contemporaneous_12w": ols(df["gas_chg_12w"], df["rel"].rolling(12).sum()),
}
out = {"window": f"{df.index[0].date()} -> {df.index[-1].date()}", "n_weeks": int(len(df)), "tests": tests}
prim = tests["primary_12w_to_fwd4w"]
sec_ok = sum(1 for k in ("secondary_4w_to_fwd1w", "secondary_8w_to_fwd4w") if tests[k]["beta"] < 0)
out["gate_pass"] = bool(prim["beta"] < 0 and prim["p_beta"] < 0.05 and sec_ok >= 1)
out["gate_reason"] = (f"primary beta={prim['beta']} p={prim['p_beta']}; "
                      f"secondary negative count={sec_ok}/2")
print(json.dumps(out, indent=2, ensure_ascii=False))
(HERE / "leadlag_results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
df.to_csv(HERE / "weekly.csv")
