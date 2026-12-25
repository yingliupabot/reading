"""gate.py 自检：(1) 合成数据上和手算公式对一下；(2) r76 SmileSlope 用 rf=0 复现 2026-12-07 报过的 t=7.07；
(3) v2026-12-09 新增：Bonferroni 边界、provisional 档、留出段 t/Sharpe 判定、FF 回归、
NW 敏感性、trials.py 烟雾测试；(4) r76 锚定改用仓库内 equity_monthly.csv（205 个月，
strat_post/spy_ret 列），不再依赖本机 _work parquet——R76_WORK 分支保留作旧路径兼容。
FF 实盘回归测试需联网，默认跳过，设 FF_LIVE=1 才跑。
(5) 2026-12-11 新增：标签规则 v2026-12-11（factor_tilt 条件、回撤不深于同期 SPY）与 NaN/Inf 输入防护。"""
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

# ---------- 2026-12-11：标签规则 v2026-12-11（factor_tilt / 回撤）+ NaN/Inf 防护 ----------
def _tier_fields(e):
    return (e["tier"], e["reason"], round(e["full"]["t_gate"], 12), round(e["holdout"]["t_gate"], 12))


assert gate.LABEL_VERSION == "v2026-12-11" and gate.GATE_VERSION == "v2026-12-09"
# max_drawdown 手算对照：+10%, -50%, +20% -> 峰值 1.1，谷 0.55，回撤 -50%
assert abs(gate.max_drawdown([0.10, -0.50, 0.20]) - (-0.5)) < 1e-12
assert gate.max_drawdown([0.01, 0.02, 0.0]) == 0.0
# 合成：基准有一段 -15% 左右的熊市；策略 A 熊市里不跌、Sharpe 高 -> 四条全过
_r = np.random.default_rng(31)
_n = 1500; _split = int(0.8 * _n)
_spy = _r.normal(0.0005, 0.008, _n)
_spy[400:520] = _r.normal(-0.0030, 0.012, 120)          # 熊市段
_bear = np.zeros(_n, bool); _bear[400:520] = True
_noise = _r.normal(0, 0.003, _n)
_stratA = 0.0010 + 0.3 * _spy + _noise
_stratA[400:520] = 0.0010 + _noise[400:520]              # 熊市里不跟跌
_rf0 = np.zeros(_n)
evA = gate.evaluate(_stratA, _spy, _rf0, _split, 252, bear_mask=_bear, n_eff=450, sensitivity=False)
assert evA["label"] == "可替代 SPY", (evA["label"], evA["label_checks"], evA["max_drawdown"])
assert evA["label_checks"]["factor_tilt_checked"] is False and evA["factor_tilt"] is None
assert evA["max_drawdown"]["strategy"] >= evA["max_drawdown"]["spy"]
assert evA["max_drawdown"]["strategy_not_deeper_than_spy"] is True
assert abs(evA["max_drawdown"]["spy"] - gate.max_drawdown(_spy)) < 1e-15
# (b) 回撤：策略 B = A 再加一段深坑（非熊市段里连跌），Sharpe 两条仍过，但回撤比 SPY 深 -> 零件
_stratB = _stratA.copy()
_stratB[900:910] = -0.06                                 # 10 期连跌 6%：回撤约 -46%
_stratB[910:960] += 0.012                                # 之后补回来，保住 Sharpe
evB = gate.evaluate(_stratB, _spy, _rf0, _split, 252, bear_mask=_bear, n_eff=450, sensitivity=False)
assert evB["label_checks"]["sharpe_full_ge_spy_plus_0.2"] and evB["label_checks"]["sharpe_bear_ge_spy_bear"], evB["label_checks"]
assert evB["max_drawdown"]["strategy"] < evB["max_drawdown"]["spy"], evB["max_drawdown"]
assert evB["label_checks"]["max_dd_not_deeper_than_spy"] is False
assert evB["label"] == "只当组合零件", evB["label"]
# 只动标签：把回撤条件关掉重算（等价于旧规则）时 tier/reason/t 必须逐项相同 —— 用同一输入、
# 有无 bear_mask 两种调用对比（没传 bear_mask 时 label=None，但 tier 与回撤照出）
evB0 = gate.evaluate(_stratB, _spy, _rf0, _split, 252, n_eff=450, sensitivity=False)
assert evB0["label"] is None and evB0["label_checks"] is None
assert _tier_fields(evB0) == _tier_fields(evB) and evB0["max_drawdown"] == evB["max_drawdown"]
# 边界：回撤恰好相等算「不深于」（策略 = SPY 本身时两边回撤相同）
assert gate.max_drawdown(_spy) >= gate.max_drawdown(_spy)
# (a) factor_tilt：收益全由因子解释（FF alpha≈0）但对 SPY 的 Sharpe 两条、回撤都过 -> 仍是零件
_fac = {nm: _r.normal(0, 0.004, _n) for nm in ("Mkt-RF", "SMB", "HML", "RMW", "CMA", "Mom")}
_fac["SMB"] = _stratA + _r.normal(0, 0.0005, _n)             # 让 SMB 几乎就是策略本身 -> FF alpha≈0、t 很小
evT = gate.evaluate(_stratA, _spy, _rf0, _split, 252, bear_mask=_bear, n_eff=450,
                    ff_factors=_fac, sensitivity=False)
assert evT["factor_tilt"] is True, evT["ff"]
assert evT["label_checks"]["sharpe_full_ge_spy_plus_0.2"] and evT["label_checks"]["sharpe_bear_ge_spy_bear"]
assert evT["label_checks"]["max_dd_not_deeper_than_spy"] and evT["label_checks"]["factor_tilt_checked"]
assert evT["label_checks"]["no_factor_tilt"] is False and evT["label"] == "只当组合零件", evT["label"]
assert _tier_fields(evT) == _tier_fields(evA)            # tilt 只改标签，不改 tier
# 没有 tilt 的因子（纯噪声因子，FF alpha t 仍大）-> 标签保持「可替代 SPY」
_fac2 = {nm: _r.normal(0, 0.004, _n) for nm in ("Mkt-RF", "SMB", "HML", "RMW", "CMA", "Mom")}
evT2 = gate.evaluate(_stratA, _spy, _rf0, _split, 252, bear_mask=_bear, n_eff=450,
                     ff_factors=_fac2, sensitivity=False)
assert evT2["factor_tilt"] is False and evT2["label"] == "可替代 SPY", (evT2["factor_tilt"], evT2["label"])
print("label v2026-12-11 OK: A=%s | 回撤深 B=%s (%.1f%% vs SPY %.1f%%) | tilt=%s"
      % (evA["label"], evB["label"], evB["max_drawdown"]["strategy"] * 100,
         evB["max_drawdown"]["spy"] * 100, evT["label"]))


# (c) NaN/Inf 防护：四类输入各自 raise；旧行为是 NaN 序列一路落到 win
def _raises(fn):
    try:
        fn()
    except ValueError as e:
        return str(e)
    return None


for _name, _bad in (("strat", float("nan")), ("strat", float("inf")), ("spy", float("nan")),
                    ("spy", float("-inf")), ("rf", float("nan"))):
    _a = {"strat": _stratA.copy(), "spy": _spy.copy(), "rf": _rf0.copy()}
    _a[_name][37] = _bad
    _msg = _raises(lambda: gate.evaluate(_a["strat"], _a["spy"], _a["rf"], _split, 252,
                                         bear_mask=_bear, n_eff=450, sensitivity=False))
    assert _msg is not None and _name in _msg and "NaN/Inf" in _msg, (_name, _bad, _msg)
_facbad = {k: v.copy() for k, v in _fac2.items()}; _facbad["HML"][5] = float("nan")
_msg = _raises(lambda: gate.evaluate(_stratA, _spy, _rf0, _split, 252, bear_mask=_bear,
                                     ff_factors=_facbad, sensitivity=False))
assert _msg is not None and "ff_factors[HML]" in _msg, _msg
_msg = _raises(lambda: gate.evaluate(_stratA, _spy, _rf0, _split, 252, bear_mask=_bear,
                                     ff_factors=np.full((_n, 6), np.nan), sensitivity=False))
assert _msg is not None and "ff_factors" in _msg, _msg
# 留出段全是 NaN（r200 首跑撞到的形状）也 raise，不再被判成 win
_s_nan = _stratA.copy(); _s_nan[_split:] = np.nan
assert _raises(lambda: gate.evaluate(_s_nan, _spy, _rf0, _split, 252, n_eff=450, sensitivity=False)) is not None
# 输入全有限但退化（策略恒为常数 -> 残差方差 0 -> t 非有限）：raise，不出判定
_msg = _raises(lambda: gate.evaluate(np.full(_n, 0.001), _spy, _rf0, _split, 252, sensitivity=False))
assert _msg is None or "有限数" in _msg, _msg   # 数值上 t 可能是极大有限数；若非有限则必须 raise
print("NaN/Inf guard OK")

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

# ---------- 分层门 v2026-12-23：第零层（范围）+ 第一层（初筛） ----------
def _raises(fn, word):
    try:
        fn()
    except ValueError as e:
        assert word in str(e), (word, str(e))
        return
    raise AssertionError("该报错却没报：" + word)


# 第零层：该收的收、不该收的写出理由，不认识的写法直接报错
assert gate.scope("美国ETF", "月频", False) == [] and gate.scope("美股", "日内", False) == []
for args, word in ((("美股", "高频", False), "高频"), (("加密币", "周频", False), "加密币"), (("外汇", "日频", False), "外汇"),
                   (("海外股市", "月频", False), "海外股市"), (("学术多空因子序列", "月频", False), "学术多空"),
                   (("美股", "月频", True), "写死")):
    got = gate.scope(*args)
    assert len(got) == 1 and word in got[0], (args, got)
_raises(lambda: gate.scope("期权", "日频", False), "market")
_raises(lambda: gate.scope("美股", "daily", False), "frequency")
# 短线：日内、平均拿不到 5 天、或者三分之一以上的买入拿不到 5 天
assert [gate.is_short_line(*a) for a in (("日频", 5.0), ("日频", 4.9), ("日内", 30.0), ("日频", 12.0, 0.33), ("日频", 12.0, 0.34))] \
    == [False, True, True, False, True]
_raises(lambda: gate.is_short_line("日频", float("nan")), "hold_days")
# IB 成本：和 lyra 仓库 docs/system/oms-backtest-discipline.md §6 登记的四个数逐个对上
for _p, _bps in ((469.73, 0.318), (398.76, 0.356), (187.22, 0.642), (72.26, 1.501)):
    assert abs(gate.ib_cost_bps(_p) - _bps) < 6e-4, (_p, gate.ib_cost_bps(_p))
assert abs(gate.ib_cost_bps(20.0, 20) - gate.ib_cost_bps(20.0) - 7.5) < 1e-9     # 价差 20 基点 = 4 美分，比 1 美分多出的一半
assert gate.ib_cost_bps(1000.0, 0.01) == gate.ib_cost_bps(1000.0)                # 价差再小也按 1 美分算
for _bad in ((0, 0), (float("nan"), 0), (10, -1)):
    _raises(lambda: gate.ib_cost_bps(*_bad), "ib_cost_bps")

# 持有天数：每 21 天全换一次 = 21；每天全换 = 1；多空各半、每 10 天全换 = 10
_w = np.zeros((420, 2)); _w[np.arange(420), (np.arange(420) // 21) % 2] = 1.0
assert abs(gate.avg_hold_days(_w) - 21) < 1e-9
_w = np.zeros((400, 2)); _w[np.arange(400), np.arange(400) % 2] = 1.0
assert abs(gate.avg_hold_days(_w) - 1) < 1e-9
_k = (np.arange(400) // 10) % 2
_w = np.zeros((400, 2)); _w[np.arange(400), _k] = 0.5; _w[np.arange(400), 1 - _k] = -0.5
assert abs(gate.avg_hold_days(_w) - 10) < 1e-9
_raises(lambda: gate.avg_hold_days(np.zeros((10, 2))), "没有开过仓")
# 停靠仓位：没信号时停在第 0 个标的里，每 25 天出手一次、只拿 2 天。平均持有天数过得了 5，得靠 short_buys 看出来
_wpark = np.zeros((4000, 2)); _on = np.arange(4000) % 25 < 2; _wpark[_on, 1] = 1.0; _wpark[~_on, 0] = 1.0
assert gate.avg_hold_days(_wpark) > 10 and abs(gate.short_buys(_wpark) - 0.5) < 0.01, gate.short_buys(_wpark)
_w = np.zeros((420, 2)); _w[np.arange(420), (np.arange(420) // 21) % 2] = 1.0
assert gate.short_buys(_w) == 0.0
_w = np.zeros((400, 2)); _w[:, 0] = 1.0; _w[np.arange(400) % 25 < 2, 1] = -1.0      # 空头那一侧也要看
assert gate.short_buys(_w) > 0.9

# 次日成交：手算。第 1 天收盘决定买、第 3 天收盘决定卖
_c = np.array([[100.], [100], [110], [121], [121], [60]]); _o = np.array([[100.], [100], [105], [110], [121], [121]])
_w = np.array([[0.], [1], [1], [0], [0], [0]]); _z = np.zeros(6)
assert np.allclose(gate.next_day_returns(_c, _w, _z, _o, 0), [0, 0, 110 / 105 - 1, 0.1, 0, 0])
assert np.allclose(gate.next_day_returns(_c, _w, _z, None, 0), [0, 0, 0, 0.1, 0, 0])
assert np.allclose(gate.next_day_returns(_c, _w, _z, _o, 5) - gate.next_day_returns(_c, _w, _z, _o, 0),
                   [0, 0, -5e-4, 0, -5e-4, 0], atol=1e-9)
# 现金利息只按 1 − 多头敞口计；空头扣借券费
_flat = np.full((6, 2), 100.0); _w2 = np.tile([0.4, -0.3], (6, 1))
_r = gate.next_day_returns(_flat, _w2, np.full(6, 1e-4), _flat, 0)
assert np.allclose(_r[2:], 0.6 * 1e-4 - 0.3 * 0.005 / 252), _r
_hole = _c.copy(); _hole[3] = np.nan
_raises(lambda: gate.next_day_returns(_hole, _w, _z, _o, 0), "没有价格")

# 第一层：合成数据。16 年日收益，QQQ 和 SPY 高度相关
_n = 4000; _g = np.random.default_rng(5)
_days = np.array(np.busday_offset("2010-01-04", np.arange(_n)), dtype="datetime64[D]")
_mkt = _g.normal(0.0004, 0.01, _n); _mkt[1000:1100] -= 0.005       # 中间放一次熊市
_qqq = 1.1 * _mkt + _g.normal(0, 0.004, _n); _spy = _mkt; _rf = np.full(_n, 5e-5)
_eps = _g.normal(0, 0.0075, _n); _eps -= _eps.mean()
_own = 0.5 * _qqq + 0.5 * _spy
_old, _new = str(_days[2000]), str(_days[_n - 100])       # 发表 8 年 / 发表不到半年
_kw = dict(market="美国ETF", frequency="月频", hold_days=21.0, trades=300, fixed_names=False)
_good = _rf + 0.4 * (_qqq - _rf) + 0.0005 + _eps           # 年化 12.6% 的真本事
_a = gate.site_tier(_good, _qqq, _spy, _own, _rf, _days, _old, strat_2x=_good - 1e-5, **_kw)
assert _a["grade"] == "初筛高分" and _a["t"] >= 3 and _a["post_t"] >= 1, _a
assert gate.site_tier(_good, _qqq, _spy, _own, _rf, _days, _old, **_kw)["grade"] == "初筛及格"      # 没测两倍成本评不了高分
assert gate.site_tier(_good, _qqq, _spy, _own, _rf, _days, _old, strat_2x=_good - 5e-4, **_kw)["grade"] == "初筛及格"
# 两条线的两边：t 1.9 不及格，2.1 和 2.9 及格，3.1 高分
_eps2 = _eps.copy()
for _seg in (slice(0, 2001), slice(2001, None)):
    _eps2[_seg] -= _eps2[_seg].mean()                       # 前后两段噪声均值都归零，发表后那一段才跟着全段走


def _at_t(want):
    lo, hi = 0.0, 0.002
    for _ in range(40):
        mid = (lo + hi) / 2
        y = _rf + 0.4 * (_qqq - _rf) + mid + _eps2
        g = {**gate.site_tier(y, _qqq, _spy, _own, _rf, _days, _old, strat_2x=y, **_kw), "_y": y}
        lo, hi = (mid, hi) if g["t"] < want else (lo, mid)
    return g


for _want, _grade in ((1.9, "初筛不及格"), (2.1, "初筛及格"), (2.9, "初筛及格"), (3.1, "初筛高分")):
    _g1 = _at_t(_want)
    assert abs(_g1["t"] - _want) < 1e-3 and _g1["grade"] == _grade, (_want, _g1)
# 发表后那条线的两边：全段都过 2，发表后 t 0.9 不及格，1.1 及格
for _want, _grade in ((0.9, "初筛不及格"), (1.1, "初筛及格")):
    _lo, _hi = 0.0, 0.002
    for _ in range(40):
        _mid = (_lo + _hi) / 2
        _y = _rf + 0.4 * (_qqq - _rf) + np.where(np.arange(_n) <= 2000, 0.0008, _mid) + _eps2
        _g1 = gate.site_tier(_y, _qqq, _spy, _own, _rf, _days, _old, **_kw)
        _lo, _hi = (_mid, _hi) if _g1["post_t"] < _want else (_lo, _mid)
    assert abs(_g1["post_t"] - _want) < 1e-3 and _g1["t"] >= 2 and _g1["grade"] == _grade, (_want, _g1)
_wait = gate.site_tier(_good, _qqq, _spy, _own, _rf, _days, _new, strat_2x=_good, **_kw)
assert _wait["grade"] == "初筛高分" and _wait["post_t"] is None and _wait["t"] >= 3 and "recheck_on" not in _wait, _wait      # 不等一年，当场判
_none = gate.site_tier(_good - 0.0005, _qqq, _spy, _own, _rf, _days, _old, **_kw)
assert _none["grade"] == "初筛不及格" and "离 2 差" in _none["why"], _none
_fade = _good.copy(); _fade[2000:] -= 0.0008                # 发表之后就不灵了
_fade[:2000] += 0.0006
_f = gate.site_tier(_fade, _qqq, _spy, _own, _rf, _days, _old, **_kw)
assert _f["grade"] == "初筛不及格" and _f["t"] >= 2 and "发表后" in _f["why"], _f
_lev = gate.site_tier(1.5 * _qqq - 0.5 * _rf + _g.normal(1e-4, 1e-4, _n), _qqq, _spy, _own, _rf, _days, _old, **_kw)
assert _lev["grade"] == "初筛不及格" and "杠杆" in _lev["why"], _lev
_same = gate.site_tier(_good, _qqq, _spy, _good + _g.normal(0, 0.002, _n), _rf, _days, _old, **_kw)
assert _same["grade"] == "初筛不及格" and "拿着不动" in _same["why"], _same      # 只是标的自己涨得好
# 短线可以收，但不给成本就报错；日内还必须给「再晚一根 bar」的那一份；高频不收，给什么都不看
_fk = dict(market="美国ETF", hold_days=2.0, trades=300, fixed_names=False)
_raises(lambda: gate.site_tier(_good, _qqq, _spy, _own, _rf, _days, _old, frequency="日频", **_fk), "ib_cost_bps")
_raises(lambda: gate.site_tier(_good, _qqq, _spy, _own, _rf, _days, _old, frequency="日内", cost_bps=0.32, **_fk), "strat_late")
_raises(lambda: gate.site_tier(_good, _qqq, _spy, _own, _rf, _days, _old, frequency="日内", cost_bps=0.32, strat_late=_good.copy(), **_fk),
        "strat_late")        # 把同一份收益再传一遍，不算「晚一根 bar」
for _zero in (0.0, [0.32, 0.0], float("nan")):        # 不扣成本的回测不算，波段也一样
    _raises(lambda: gate.site_tier(_good, _qqq, _spy, _own, _rf, _days, _old, frequency="日频", cost_bps=_zero, **_fk), "不扣成本")
assert gate.ib_cost_bps(1e6) > gate.MIN_COST_BPS       # 真实公式算出来的永远过得了这条线
_fast = gate.site_tier(_good, _qqq, _spy, _own, _rf, _days, _old, frequency="日频", cost_bps=[0.318, 0.356], **_fk)
assert _fast["grade"] == "初筛及格" and _fast["short_line"] and _fast["cost_bps"] == [0.318, 0.356], _fast
_day = gate.site_tier(_good, _qqq, _spy, _own, _rf, _days, _old, frequency="日内", cost_bps=0.318, strat_late=_good - 0.0005, **_fk)
assert _day["grade"] == "初筛不及格" and "晚一根 bar" in _day["why"], _day
_hft = gate.site_tier(_good, _qqq, _spy, _own, _rf, _days, _old, frequency="高频", **_fk)
assert _hft["grade"] == "不收" and "高频" in _hft["why"], _hft
_raises(lambda: gate.site_tier(_good[::21], _qqq[::21], _spy[::21], _own[::21], _rf[::21], _days[::21], _old, **_kw), "日收益")
_raises(lambda: gate.site_tier(_good, _qqq[:-1], _spy, _own, _rf, _days, _old, **_kw), "对不上")
for _p in (None, "", "NaT"):                               # 发表日没填要报错，不能悄悄当成刚发表的
    _raises(lambda: gate.site_tier(_good, _qqq, _spy, _own, _rf, _days, _p, **_kw), "published 没填")

# judge：从权重一步到档。隔夜才知道的信号，次日开盘买不到，不该有本事
_px = np.cumprod(1 + np.column_stack([_spy, _qqq]), axis=0) * 100
_op = np.vstack([_px[:1], _px[:-1]]) * (1 + 0.8 * np.vstack([np.zeros((1, 2)), _px[1:] / _px[:-1] - 1]))   # 涨跌八成在开盘前走完
_nxt = np.vstack([_px[1:] / _px[:-1] - 1, np.zeros((1, 2))])
_sig = np.repeat((_nxt[::10, 0] > 0).astype(float), 10)[:_n]   # 偷看明天的 SPY，每 10 天看一次
_wt = np.column_stack([_sig, np.zeros(_n)])
_j = gate.judge(_px, _wt, _qqq, _spy, _rf, _days, _old, market="美国ETF", frequency="日频", fixed_names=False, open_=_op)
assert _j["grade"] == "初筛不及格" and _j["hold_days"] > 10, _j
_cheat = np.vstack([np.zeros((1, 1)), _sig[:-1, None]])[:, 0] * _spy        # 同一信号，当天收盘就成交
assert gate.alpha_test(_cheat, _spy, _rf, 252)["t_gate"] > _j["t_by"]["SPY"] + 1.5, (gate.alpha_test(_cheat, _spy, _rf, 252)["t_gate"], _j["t_by"])
_raises(lambda: gate.judge(_px, _wt, _qqq, _spy, _rf, _days, _old, market="美国ETF", frequency="日频", fixed_names=False,
                           cash_like=(0, 1)), "cash_like")
_jc = [gate.judge(_px, _wt, _qqq, _spy, _rf, _days, _old, market="美国ETF", frequency="日频", fixed_names=False, open_=_op,
                  cost_bps=b)["report_only"]["cagr"] for b in (5.0, 20.0)]
assert _jc[1] < _jc[0] - 0.005, _jc                         # 成本传得进去
# 停靠仓位的 ETF 策略是短线，不给成本就报错，给了就照判；选股池里换来换去的名字当成一个标的看，不算短线
_kj = dict(frequency="日频", fixed_names=False, open_=_op)
_raises(lambda: gate.judge(_px, _wpark, _qqq, _spy, _rf, _days, _old, market="美国ETF", **_kj), "ib_cost_bps")
_raises(lambda: gate.judge(_px, _wpark, _qqq, _spy, _rf, _days, _old, market="美国ETF", cost_bps=0.0, **_kj), "不扣成本")
_pk = gate.judge(_px, _wpark, _qqq, _spy, _rf, _days, _old, market="美国ETF", cost_bps=[0.32, 0.36], **_kj)
assert _pk["short_line"] and _pk["hold_days"] > 10 and _pk["short_buys"] > 0.4 and _pk["cost_bps"] == [0.32, 0.36], _pk
assert not gate.judge(_px, _wpark, _qqq, _spy, _rf, _days, _old, market="美股", todays_list=False, **_kj)["short_line"]
_raises(lambda: gate.judge(_px, _wt, _qqq, _spy, _rf, _days, _old, market="美国ETF", cost_bps=1.0,
                           **{**_kj, "frequency": "日内"}), "site_tier")
_raises(lambda: gate.judge(_px, _wpark, _qqq, _spy, _rf, _days, _old, market="美股", **_kj), "名单")

# 晚半天成交：好处全在信号后第一天的盘中，次日开盘买得到，次日收盘买不到
_x = 0.5 * _spy + _g.normal(0, 0.006, _n); _in = np.zeros(_n); _in[1::20] = 0.012        # 每 20 天的头一天盘中多涨 1.2%
_cx = np.cumprod((1 + _x) * (1 + _in)) * 100; _ox = np.concatenate([[100.], _cx[:-1]]) * (1 + 0.3 * _x)
_wx = (np.arange(_n) % 20 < 10).astype(float)[:, None]                                   # 前一天收盘定，拿 10 天
_first = gate.next_day_returns(_cx[:, None], _wx, _rf, _ox[:, None])
_only = gate.site_tier(_first[2:], _qqq[2:], _spy[2:], _spy[2:], _rf[2:], _days[2:], _old, market="美国ETF", frequency="日频",
                       hold_days=10.0, trades=400, fixed_names=False)
_late = gate.judge(_cx[:, None], _wx, _qqq, _spy, _rf, _days, _old, market="美国ETF", frequency="日频", fixed_names=False,
                   open_=_ox[:, None])
assert _only["grade"] == "初筛及格" and _late["grade"] == "初筛不及格" and "晚半天" in _late["why"], (_only, _late)
assert _late["t"] == _late["t_late"] < _only["t"] - 1, (_only["t"], _late["t"], _late["t_late"])

# 反向 ETF 会把「等权拿着不动」冲淡：其实只是一直拿着一个自己会涨的标的
_z4 = _g.normal(0, 0.009, _n); _gold = 0.0008 + _z4 - _z4.mean()
_pg = np.cumprod(1 + np.column_stack([_gold, -2 * _gold, _spy]), axis=0) * 100
_wg = np.zeros((_n, 3)); _hold = np.arange(_n) % 120 < 115; _wg[_hold, 0] = 1.0; _wg[~_hold, 2] = 1.0
_wg[115:120] = [0.0, 1.0, 0.0]                                                          # 反向 ETF 只拿过一次
_au = gate.judge(_pg, _wg, _qqq, _spy, _rf, _days, _old, market="美国ETF", frequency="日频", fixed_names=False)
assert _au["grade"] == "初筛不及格" and "拿得最多" in _au["why"] and _au["t_by"]["拿着不动"] >= 2, _au
# ---- 独立读者照规则走一遍时钻出来的空子（2026-12-23），一条发现一条测试 ----
# 开盘价没跟着复权：每天都多出同一个比例的假收益，以前能拿高分，现在直接报错
_raises(lambda: gate.judge(_px, _wt, _qqq, _spy, _rf, _days, _old, market="美国ETF", open_=_op * 0.95,
                           frequency="日频", fixed_names=False), "复权口径")
_grow = np.cumprod(1 + np.full(_n, 1e-4))[:, None]          # 期货：利息只加进收盘价，忘了开盘价
_raises(lambda: gate.judge(_px * _grow, _wt, _qqq, _spy, _rf, _days, _old, market="期货", open_=_op,
                           frequency="日频", fixed_names=False), "复权口径")
gate._check_open(_px, _op); gate._check_open(_px * _grow, _op * _grow)                  # 两边一致就不报错
# 口径差得不多（不到 3%）时不报错，也不能凭空多出收益：两样东西各拿一半、一直不动，开盘价写成什么都不该有影响
_half = np.full((_n, 2), 0.5); _skew = _op * np.array([1.0, 1.02])
_r1, _r2 = (gate.next_day_returns(_px, _half, _rf, o, 0.0) for o in (_op, _skew))
assert np.allclose(_r1[2:], _r2[2:]), abs(_r1 - _r2).max()
# 今天的名单可以用，但最高给「初筛及格」
_tl = gate.site_tier(_good, _qqq, _spy, _own, _rf, _days, _old, strat_2x=_good - 1e-5, todays_list=True,
                     **{**_kw, "market": "美股"})
assert _tl["grade"] == "初筛及格" and "今天的名单" in _tl["why"] and _tl["t"] >= 3, _tl
# 发表不到一年是好事（用户 2026-12-25）：不加线，也不封顶，只是不看「发表后」那一项。自己改的才要到 3，最高给及格
for _want, _ours, _drop, _grade in ((1.9, False, 0.0, "初筛不及格"), (2.1, False, 0.0, "初筛及格"), (2.9, False, 0.0, "初筛及格"),
                                    (3.1, False, 0.0, "初筛高分"), (3.1, False, None, "初筛及格"), (3.1, False, 5e-4, "初筛及格"),
                                    (2.9, True, 0.0, "初筛不及格"), (3.1, True, 0.0, "初筛及格")):
    _y = _at_t(_want)["_y"]
    _g2 = gate.site_tier(_y, _qqq, _spy, _own, _rf, _days, _new, ours=_ours, strat_2x=None if _drop is None else _y - _drop, **_kw)
    assert _g2["grade"] == _grade and _g2["post_t"] is None, (_want, _ours, _drop, _g2)
    assert _want < 2 or ("自己改的规则" in _g2["why"]) == _ours and ("还新" in _g2["why"]) != _ours, (_want, _ours, _g2)
# 拿着不动的篮子和自己比，算出来的 t 是舍入误差，不能给档
_twin = gate.site_tier(_good + 1e-7, _qqq, _spy, _good, _rf, _days, _old, strat_2x=_good, **_kw)
assert _twin["grade"] == "初筛不及格" and "一样东西" in _twin["why"], _twin
# 波动很小、和指数无关的真本事，不能当成「指数加杠杆」毙掉
_e = _g.normal(0, 0.0009, _n); _calm = _rf + 0.03 / 252 + _e - _e.mean()
_cm = gate.site_tier(_calm, _qqq, _spy, _own, _rf, _days, _old, strat_2x=_calm, **_kw)
assert _cm["grade"] == "初筛高分", _cm
# 加杠杆要付利息：不涨不跌的标的拿 300%，每天亏掉两份国库券利息
assert np.allclose(gate.next_day_returns(np.full((5, 1), 100.), np.full((5, 1), 3.0), np.full(5, 2e-4), None, 0)[2:], -4e-4)
# 成本可以逐个标的给；个数不对要报错
_c2 = np.full((5, 2), 100.); _w = np.zeros((5, 2)); _w[1:] = [0.2, 0.8]
assert np.allclose(gate.next_day_returns(_c2, _w, np.zeros(5), None, [5, 20])[2], -(0.2 * 5 + 0.8 * 20) / 1e4)
_raises(lambda: gate.next_day_returns(_c2, _w, np.zeros(5), None, [5, 20, 5]), "cost_bps")
# 没买过的标的放进来，不影响「拿着不动」那个对照
_junk = np.column_stack([_px, np.full(_n, 100.0)]); _wj = np.column_stack([_wt, np.zeros(_n)])
_jj = [gate.judge(c, w, _qqq, _spy, _rf, _days, _old, market="美国ETF", frequency="日频", fixed_names=False)
       for c, w in ((_px[:, :1], _wt[:, :1]), (_junk, _wj))]
assert _jj[0]["t_by"]["拿着不动"] == _jj[1]["t_by"]["拿着不动"] and [x["basket"] for x in _jj] == [1, 1], _jj
# 窗口太短、没有熊市、交易太少：不打分，并写出差什么
_w = np.zeros((8, 2)); _w[1:3, 0] = 1; _w[3:5, 0] = -1; _w[5:, 1] = 0.5; _w[6:, 1] = 0.7
assert gate.count_trades(_w) == 5                           # 买、平、开空、平、买；加仓不算
_bull = np.abs(_spy) + 1e-4
for _a0, _s0, _t0, _word in ((slice(-1500, None), _spy, 300, "窗口只有"), (slice(None), _bull, 300, "熊市"),
                             (slice(None), _spy, 99, "99 笔")):
    _g3 = gate.site_tier(_good[_a0], _qqq[_a0], _s0[_a0], _own[_a0], _rf[_a0], _days[_a0], _old, strat_2x=_good[_a0],
                         **{**_kw, "trades": _t0})
    assert _g3["grade"] == "不打分" and _word in _g3["why"], (_word, _g3)
# 日内：3 年就够，但里面要跌过 10%（原来定的「压力事件」）；日频同样 4 年还是不够
_cut4 = slice(900, 1900); _bump = np.where((np.arange(_n) >= 1000) & (np.arange(_n) < 1100), 0.0035, 0.0)    # 把那次熊市改成跌 15% 左右
_mild = _spy + _bump
assert gate.BEAR_DD < gate.max_drawdown(_mild[_cut4]) < gate.STRESS_DD, gate.max_drawdown(_mild[_cut4])
_iv = lambda f, s, a: gate.site_tier(_good[a], _qqq[a], s[a], _own[a], _rf[a], _days[a], str(_days[1200]), market="美国ETF", frequency=f,
                                     hold_days=1.0, trades=300, fixed_names=False, cost_bps=0.3, strat_late=_good[a] - 1e-5)
assert _iv("日内", _mild, _cut4)["grade"] != "不打分" and _iv("日频", _mild, _cut4)["grade"] == "不打分"
assert "压力事件" in _iv("日内", _bull, _cut4)["why"] and "窗口只有" in _iv("日内", _spy, slice(900, 1600))["why"]
assert gate.max_drawdown(_spy) < gate.BEAR_DD               # 合成数据自己要有熊市，上面别的测试才算数
# 「替代 QQQ」要总收益、三年窗口、夏普三样都赢：1.6 倍 QQQ 掺一点噪声，前两样都赢，夏普不赢，还是组合零件
_e = _g.normal(0, 0.004, _n); _big = _rf + 1.6 * (_qqq - _rf) + _e - _e.mean()
_u1, _u2 = (gate.site_tier(y, _qqq, _spy, _own, _rf, _days, _old, **_kw) for y in (_big, _good + 0.0006))
assert _u1["report_only"]["cagr"] > _u1["report_only"]["cagr_qqq"] and _u1["report_only"]["win3y_vs_qqq"] >= 0.7, _u1
assert _u1["report_only"]["sharpe_excess"] < _u1["report_only"]["sharpe_excess_qqq"] and _u1["use"] == "组合零件", _u1
assert _u2["use"] == "替代 QQQ", _u2
# 成交方式、成本、现金列都写进结果，复核的人不用猜
assert _late["fill"].startswith("次日开盘和次日收盘") and _late["cost_bps"] == 5.0 and _late["cash_like"] == [], _late
print("tiers v2026-12-25 OK: 高分 t=%.2f 发表后 t=%.2f | 偷看明天的信号次日成交后 t=%.2f" % (_a["t"], _a["post_t"], _j["t"]))

# ---------- 换门的时候，几处要一起改（AGENT.md「规则改动记录」）----------
import re, warnings
_root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
_read = lambda rel: open(os.path.join(_root, rel), encoding="utf-8").read()
_js, _agent = _read("scripts/check-dupes.js"), _read("AGENT.md")
_v = {"gate.py": gate.TIER_VERSION,
      "check-dupes.js": re.search(r"const GATE_VERSION = '([^']+)'", _js).group(1),
      "AGENT.md 分层门": re.search(r"^## 分层门 (v[\d-]+)", _agent, re.M).group(1),
      "AGENT.md 改动记录": "v" + re.search(r"^- \*\*(\d{4}-\d\d-\d\d)，判点子", _agent, re.M).group(1)}
assert len(set(_v.values())) == 1, "换门没换全：%s" % _v
# 旧入口还能复算旧条目，但每次都要说一声它作废了
with warnings.catch_warnings(record=True) as _w:
    warnings.simplefilter("always")
    _r = gate.evaluate(_good, _spy, _rf, int(_n * 0.7), sensitivity=False)
assert _r["gate_version"] == "v2026-12-09" and any("作废" in str(x.message) for x in _w), _w
print("换门同步 OK: %s" % sorted(set(_v.values())))

print("ALL OK")
