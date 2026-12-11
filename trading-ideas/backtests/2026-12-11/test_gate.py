"""gate.py 自检：(1) 合成数据上和手算公式对一下；(2) r76 SmileSlope 用 rf=0 复现 2026-12-07 报过的 t=7.07；
(3) v2026-12-09 新增：Bonferroni 边界、provisional 档、留出段 t/Sharpe 判定、FF 回归、
NW 敏感性、trials.py 烟雾测试；(4) r76 锚定改用仓库内 equity_monthly.csv（205 个月，
strat_post/spy_ret 列），不再依赖本机 _work parquet——R76_WORK 分支保留作旧路径兼容。
FF 实盘回归测试需联网，默认跳过，设 FF_LIVE=1 才跑。"""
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

# ---------- v2026-12-09：Bonferroni 边界 ----------
# 精确值（正态近似，单侧 5%）：N=450 -> 3.6923，N=50 -> 3.0902，N=20 -> 2.8070。
# 注意：规划里写的 N=20“约 2.9”不精确（2.9 对应 N≈27）；此处按精确值测。
for nn, want in ((450, 3.6923), (50, 3.0902), (20, 2.8070)):
    got = gate.bonferroni_one_sided(nn)
    assert abs(got - want) < 0.02, (nn, got)
assert gate.win_threshold(None) == 3.0
assert gate.win_threshold(20) == 3.0          # N_eff=20 时 max(3.0, 2.81) 仍是 3.0 binding
assert abs(gate.win_threshold(450) - 3.6923) < 0.02
assert abs(gate.win_threshold(50) - 3.0902) < 0.02
print("bonferroni OK: 20->%.3f 50->%.3f 450->%.3f" % tuple(gate.bonferroni_one_sided(k) for k in (20, 50, 450)))

# ---------- v2026-12-09：provisional / candidate / holdout 分支 ----------
def _mk_series(alpha, n=1200, seed=7, ho_scale=1.0, ho_shift=0.0):
    """合成策略/基准收益：全窗口 alpha 由 alpha 控制；留出段（后 20%）可单独调
    ho_scale（留出段 alpha 缩放）与 ho_shift（留出段加性漂移）。"""
    r = np.random.default_rng(seed)
    xb = r.normal(0.0004, 0.01, n)
    yb = alpha + 0.5 * xb + r.normal(0, 0.005, n)
    split = int(0.8 * n)
    yb[split:] = ho_scale * alpha + 0.5 * xb[split:] + r.normal(0, 0.005, n - split) + ho_shift
    return yb, xb, split


def _series_at_t(target, seed, n=1200, ho_scale=2.0):
    """只缩放 alpha 分量（不缩放噪声），迭代两次逼近目标 t_gate；返回 (s, b, split)。
    注意：整体缩放收益序列不会改变 t 值，必须只动 alpha。
    ho_scale=2.0：留出段 alpha 加倍，保证留出段 t>=1.0 先过关，让 tier 只由全窗口 t 决定。"""
    alpha = 0.0003
    for _ in range(3):
        s, b, split = _mk_series(alpha, n=n, seed=seed, ho_scale=ho_scale)
        t = gate.alpha_test(s, b, np.zeros(n), 252)["t_gate"]
        if abs(t - target) < 0.05:
            break
        alpha *= target / t
    return s, b, split


# provisional：t 落在 [3.0, 3.69)，n_eff=450
s, b, split = _series_at_t(3.3, seed=11)
ev = gate.evaluate(s, b, np.zeros(len(s)), split, 252, n_eff=450, sensitivity=False)
assert 3.0 <= ev["full"]["t_gate"] < 3.6923, ev["full"]
assert ev["tier"] == "provisional" and "3.69" in ev["reason"], ev
print("provisional OK: t=%.2f tier=%s" % (ev["full"]["t_gate"], ev["tier"]))
# 同一序列、n_eff 不传时阈值退回 3.0，应为 win（向后兼容）
ev0 = gate.evaluate(s, b, np.zeros(len(s)), split, 252, sensitivity=False)
assert ev0["tier"] == "win" and ev0["win_threshold"] == 3.0, ev0
# candidate：t 在 [2, 3)
s2, b2, split2 = _series_at_t(2.5, seed=12)
ev2 = gate.evaluate(s2, b2, np.zeros(len(s2)), split2, 252, n_eff=450, sensitivity=False)
assert ev2["tier"] == "candidate", ev2
print("candidate OK: t=%.2f" % ev2["full"]["t_gate"])
# 留出段 alpha<=0 -> killed（死因写 alpha）
s3, b3, split3 = _mk_series(0.0006, seed=13, ho_scale=-1.0)
ev3 = gate.evaluate(s3, b3, np.zeros(len(s3)), split3, 252, sensitivity=False)
assert ev3["tier"] == "killed" and "留出段 alpha" in ev3["reason"], ev3
# 留出段 alpha>0 但 t<1.0 -> killed（死因写 t）：先建序列，再把留出段平移一个常数，
# 精确钉住留出段 alpha_hat=0.0001（加常数只动 alpha，不动残差/t 的分母）
s4, b4, split4 = _mk_series(0.0006, seed=14, ho_scale=0.02)
_ho = gate.alpha_test(s4[split4:], b4[split4:], np.zeros(len(s4) - split4), 252)
s4[split4:] += (0.0001 - _ho["alpha_per_period"])
ev4 = gate.evaluate(s4, b4, np.zeros(len(s4)), split4, 252, sensitivity=False)
assert ev4["holdout"]["alpha_per_period"] > 0 and ev4["holdout"]["t_gate"] < 1.0, ev4["holdout"]
assert ev4["tier"] == "killed" and "t 值" in ev4["reason"], ev4
# 留出段 alpha>0、t>=1.0 但 Sharpe<=0 -> killed（死因写 Sharpe）：构造 beta 为负的留出段
r5 = np.random.default_rng(15)
n5 = 1200; split5 = int(0.8 * n5)
xb5 = r5.normal(0.0004, 0.01, n5)
yb5 = 0.0006 + 0.5 * xb5 + r5.normal(0, 0.005, n5)
# 留出段：策略 = -基准 + 小幅正 alpha 漂移 -> alpha>0 但自身均值（Sharpe）为负
yb5[split5:] = -xb5[split5:] + 0.0002 + r5.normal(0, 0.002, n5 - split5)
ev5 = gate.evaluate(yb5, xb5, np.zeros(n5), split5, 252, sensitivity=False)
ho5 = ev5["holdout"]
assert ho5["alpha_per_period"] > 0, ho5
assert ev5["segments"]["holdout"]["sharpe"] <= 0, ev5["segments"]["holdout"]
assert ev5["tier"] == "killed" and "Sharpe" in ev5["reason"], ev5
print("holdout branches OK: alpha-kill / t-kill / sharpe-kill")
# 借券费钩子：费率 >5% 或不可借 -> killed
evb = gate.evaluate(s, b, np.zeros(len(s)), split, 252, sensitivity=False,
                    has_short_leg=True, borrow_fee_ann=0.06)
assert evb["tier"] == "killed" and "借券费" in evb["reason"], evb
evb2 = gate.evaluate(s, b, np.zeros(len(s)), split, 252, sensitivity=False,
                     has_short_leg=True, borrow_fee_ann=0.005, short_available=False)
assert evb2["tier"] == "killed" and "不可借" in evb2["reason"], evb2
print("borrow hook OK")

# ---------- v2026-12-09：FF 回归合成数据 ----------
r6 = np.random.default_rng(21)
n6 = 600
fac6 = {nm: r6.normal(0, 0.01, n6) for nm in ("Mkt-RF", "SMB", "HML", "RMW", "CMA", "Mom")}
true_beta = {"Mkt-RF": 0.8, "SMB": 0.3, "HML": -0.2, "RMW": 0.1, "CMA": 0.0, "Mom": 0.4}
y6 = 0.001 + sum(true_beta[k] * v for k, v in fac6.items()) + r6.normal(0, 0.004, n6)
ff6 = gate.alpha_test_ff6(y6, fac6, rf=np.zeros(n6), periods_per_year=12)
assert abs(ff6["alpha_per_period"] - 0.001) < 0.0005, ff6
assert abs(ff6["betas"]["Mkt-RF"] - 0.8) < 0.1 and abs(ff6["betas"]["Mom"] - 0.4) < 0.1, ff6["betas"]
assert ff6["t_gate"] > 2.0, ff6
# alpha=0 时 FF t 应小，factor_tilt 应为 True
y6b = sum(true_beta[k] * v for k, v in fac6.items()) + r6.normal(0, 0.004, n6)
ev6 = gate.evaluate(y6b, r6.normal(0.0004, 0.01, n6), np.zeros(n6), 480, 12,
                    ff_factors=fac6, sensitivity=False)
assert ev6["ff"] is not None and ev6["factor_tilt"] is True, ev6["ff"]
assert ev6["ff"]["holdout"]["ff_alpha_ann"] is not None
print("FF synthetic OK: alpha %.4f t=%.2f tilt=%s" % (ff6["alpha_per_period"], ff6["t_gate"], ev6["factor_tilt"]))

# ---------- v2026-12-09：NW 敏感性（合成 AR(1) 噪声） ----------
Xa = np.column_stack([np.ones(n), x])
sens = gate.nw_sensitivity(Xa, y)
assert sens["t_andrews"] is not None and sens["t_qs"] is not None, sens
assert sens["t_prewhitened"] is not None and 0.0 <= sens["block_bootstrap_p"] <= 1.0, sens
print("NW sensitivity OK: andrews t=%.2f qs t=%.2f prewhite t=%.2f boot p=%.3f"
      % (sens["t_andrews"], sens["t_qs"], sens["t_prewhitened"], sens["block_bootstrap_p"]))

# ---------- v2026-12-09：trials.py 烟雾测试 ----------
import trials
d = trials.deflated_sharpe(1.2, 450, 0.09, 0.0, 3.0, 2520)
assert 0.0 < d["dsr"] <= 1.0 and abs(d["sr0"] - 0.9062) < 0.01, d
assert trials.deflated_sharpe(0.3, 450, 0.09, 0.0, 3.0, 2520)["dsr"] < 0.05
sp = trials.spa_test(rng.normal(0, 0.01, (500, 20)), n_boot=200, seed=0)
assert 0.0 <= sp["p_value"] <= 1.0 and np.isfinite(sp["stat"]), sp
pbos = [trials.pbo_cscv(np.random.default_rng(s).normal(0, 0.01, (500, 20)), s=8)["pbo"]
        for s in (0, 1, 2)]
assert 0.2 < float(np.mean(pbos)) < 0.8, pbos  # 纯噪声矩阵的 PBO 均值应在 0.5 附近
wf = trials.walk_forward(y[:1200], x[:1200], n_folds=4, periods_per_year=252)
assert len(wf["folds"]) == 4 and isinstance(wf["majority_positive"], bool), wf
print("trials smoke OK: DSR %.3f SPA p=%.3f PBO mean=%.3f WF folds=%d"
      % (d["dsr"], sp["p_value"], float(np.mean(pbos)), len(wf["folds"])))

# ---------- v2026-12-09：factors.py 月度补值计数（合成数据，无需联网） ----------
# 2026-12-09 修补：月度分支只按（年，月）比较再计 filled。文件末月 2026-10 的
# 期尾日期 2026-10-31 晚于末行日期 2026-10-01 是正常的，不能把已公布月份计为补值；
# 只有 2026-11 一期是 last-value 补（r104 的 filled 应为 1，不是 2）。
import factors as _factors
_mdates = [datetime.date(2026, m, 1) for m in range(1, 11)]
_mfac = {k: np.arange(10, dtype=float) for k in _factors.FACTOR_NAMES + ["RF"]}
_mloaded = {"freq": "M", "dates": _mdates, "factors": _mfac}
_mq = [datetime.date(2026, 9, 30), datetime.date(2026, 10, 31), datetime.date(2026, 11, 30)]
_mout, _mfilled = _factors.factors_for_periods(_mq, _mloaded)
assert _mfilled == 1, _mfilled  # 只有 2026-11 是补值
assert _mout["RF"][1] == 9.0 and _mout["RF"][2] == 9.0  # 2026-10 取已公布值，2026-11 沿用末值
# 日度分支不受影响：日期晚于末日即计补值
_ddates = [datetime.date(2026, 10, d) for d in (29, 30)]
_dfac = {k: np.arange(2, dtype=float) for k in _factors.FACTOR_NAMES + ["RF"]}
_dout, _dfilled = _factors.factors_for_periods(
    [datetime.date(2026, 10, 30), datetime.date(2026, 10, 31)],
    {"freq": "D", "dates": _ddates, "factors": _dfac})
assert _dfilled == 1, _dfilled
print("factors monthly-filled OK: 2026-10 不计补值，2026-11 计 1 期；日度分支不变")

# ---------- r76 锚定（仓库内 equity_monthly.csv，205 个月） ----------
import pandas as pd
R76_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                       "options", "smileslope", "equity_monthly.csv")
if os.path.exists(R76_CSV):
    df76 = pd.read_csv(R76_CSV)
    assert len(df76) == 205, len(df76)
    s76 = df76["strat_post"].values; b76 = df76["spy_ret"].values
    r76 = gate.alpha_test(s76, b76, None, 12)
    assert abs(r76["t_ols"] - 7.07) < 0.02, r76  # 与 2026-12-07 rf=0 复现一致
    ev76 = gate.evaluate(s76, b76, np.zeros(len(s76)), 164, 12, self_financing=True,
                         n_eff=450, sensitivity=False)
    assert ev76["tier"] == "win" and abs(ev76["win_threshold"] - 3.6923) < 0.02, ev76
    print("r76 anchor OK: rf=0 t_ols %.2f t_nw %.2f | 新门 n_eff=450 仍为 %s（留出段 alpha 年化 %.2f%%，t=%.2f）"
          % (r76["t_ols"], r76["t_nw"], ev76["tier"],
             ev76["holdout"]["alpha_annual"] * 100, ev76["holdout"]["t_gate"]))
    if os.environ.get("FF_LIVE") == "1":
        import factors
        lf = factors.load_factors("M", cache_dir=os.environ.get("FF_CACHE"))
        dates76 = [pd.Timestamp(v).to_period("M").to_timestamp(how="end").date()
                   for v in df76["ym"]]
        fac76, filled76 = factors.factors_for_periods(dates76, lf)
        ff76 = gate.alpha_test_ff6(s76, fac76, rf=fac76["RF"], periods_per_year=12,
                                   self_financing=True)
        print("r76 FF6 live: alpha 年化 %.2f%% t_gate %.2f betas=%s filled=%d"
              % (ff76["alpha_annual"] * 100, ff76["t_gate"],
                 {k: round(v, 2) for k, v in ff76["betas"].items()}, filled76))
        assert ff76["t_gate"] > 2.0, ff76
else:
    print("r76 anchor SKIPPED（仓库里没有 %s）" % R76_CSV)

W = os.environ.get("R76_WORK")
if W:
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
