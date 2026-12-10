"""多重检验与过拟合诊断（Bailey & López de Prado / Hansen / CSCV）。

定位（写死在这里）：DSR / SPA / PBO 在试验收益矩阵攒够之前仅报告、不进判定——
它们默认不杀掉任何东西。原因：历史 365 条已杀试验的收益序列补不回来，矩阵只能从
新门起攒，N 会被低估（门偏松）；在 gate.py 里 dsr/spa_p/pbo 初期就是 None。
等矩阵够了、用户拍板（规划 §11 决策 2）之后，再决定它们是否进判定。

只依赖 numpy / scipy。

论文出处：
  deflated_sharpe: Bailey & López de Prado (2014), "The Deflated Sharpe Ratio:
    Correcting for Selection Bias, Backtest Overfitting and Non-Normality",
    Journal of Portfolio Management 40(5).
  spa_test: Hansen (2005), "A Test for Superior Predictive Ability",
    Journal of Business & Economic Statistics 23(4)；stationary bootstrap 用
    Politis & Romano (1994)。
  pbo_cscv: Bailey, Borwein, López de Prado & Zhu (2015/2017), "The Probability
    of Backtest Overfitting", Journal of Computational Finance；CSCV 切分法。
    PBO < 0.10 是目标值（0.05 更严）；报告自注：0.05 是二手综述里的建议值，
    hard-code 进判定之前须核对原论文 §4–5。
  walk_forward: 常规滚动/扩展窗口多折 OOS 检验（无单篇出处；折设计须预注册）。
"""
import itertools
import math

import numpy as np
from scipy import stats

_EULER_GAMMA = 0.5772156649015329


# ---------- Deflated Sharpe Ratio ----------
def deflated_sharpe(sharpe, n_trials, var_sharpes, skew, kurt, n_obs):
    """Deflated Sharpe Ratio（Bailey & López de Prado 2014）。

    输入：
      sharpe: 候选策略的 Sharpe（年化口径须与 var_sharpes 一致）；
      n_trials: 试验总数 N（家族数 N_eff，不是原始试验数）；
      var_sharpes: 全部试验 Sharpe 的方差 V（跨试验，不含候选本身的抽样方差）；
      skew / kurt: 候选策略收益的偏度与峰度（Pearson 峰度，非超额）；
      n_obs: 样本长度 T（期数）。
    输出 dict：{"dsr", "sr0", "var_sharpe_est", "n_trials", ...}。
    公式：SR0 = sqrt(V) * ((1-g) * Phi^{-1}(1 - 1/N) + g * Phi^{-1}(1 - 1/(N*e)))，
      g 为 Euler-Mascheroni 常数；Var(SR_hat) = (1/T) * (1 - skew*SR + (kurt-1)/4 * SR^2)；
      DSR = Phi((SR - SR0) / sqrt(Var(SR_hat)))。
    仅报告：DSR >= 0.95 才算通过多重检验修正（修法首选），但在 gate 里目前不进判定。"""
    sr = float(sharpe)
    n = int(n_trials)
    v = float(var_sharpes)
    t = int(n_obs)
    if n < 2:
        raise ValueError("n_trials 须 >= 2")
    if v <= 0 or t <= 0:
        raise ValueError("var_sharpes 须 > 0，n_obs 须 > 0")
    z1 = stats.norm.ppf(1.0 - 1.0 / n)
    z2 = stats.norm.ppf(1.0 - 1.0 / (n * math.e))
    sr0 = math.sqrt(v) * ((1 - _EULER_GAMMA) * z1 + _EULER_GAMMA * z2)
    var_est = (1.0 / t) * (1 - float(skew) * sr + (float(kurt) - 1) / 4.0 * sr ** 2)
    if var_est <= 0:
        raise ValueError("Sharpe 估计方差 <= 0（偏度/峰度异常），算不出 DSR")
    dsr = float(stats.norm.cdf((sr - sr0) / math.sqrt(var_est)))
    return {"dsr": dsr, "sr0": float(sr0), "var_sharpe_est": float(var_est),
            "sharpe": sr, "n_trials": n, "var_sharpes": v,
            "skew": float(skew), "kurt": float(kurt), "n_obs": t,
            "passes_095": bool(dsr >= 0.95)}


# ---------- Hansen SPA ----------
def _nw_sd_1d(x, lag=None):
    """一维序列均值的 Newey-West 标准误（sqrt(T) 尺度下的 sd，即 sd(sqrt(T)*mean)）。"""
    x = np.asarray(x, float)
    n = len(x)
    if lag is None:
        lag = int(math.floor(4.0 * (n / 100.0) ** (2.0 / 9.0)))
    xc = x - x.mean()
    s = float(xc @ xc)
    for l in range(1, lag + 1):
        w = 1.0 - l / (lag + 1.0)
        s += 2 * w * float(xc[l:] @ xc[:-l])
    return math.sqrt(max(s / n, 0.0))


def _stationary_bootstrap_indices(n, block_len, rng):
    """Politis & Romano (1994) stationary bootstrap：几何分布块长，均值 block_len。"""
    idx, got = [], 0
    while got < n:
        s0 = int(rng.integers(0, n))
        ln = int(rng.geometric(1.0 / block_len))
        take = [(s0 + j) % n for j in range(min(ln, n - got))]
        idx.extend(take)
        got += len(take)
    return np.array(idx[:n])


def spa_test(returns, benchmark=None, n_boot=1000, block_len=None, seed=0):
    """Hansen (2005) SPA 检验：N 个策略里有没有真跑赢基准的。

    输入：
      returns: (T, N) 数组，各策略逐期收益；或 (T,) 一维（N=1 时退化为单策略 t 检验）。
      benchmark: (T,) 基准逐期收益；None 时按 0 算（即检验策略收益本身是否 > 0）。
      n_boot: stationary bootstrap 次数；block_len：平均块长，默认 round(T^(1/3))。
    输出 dict：{"stat", "p_value", "best_index", "dbar", "sigma", "n_boot", "block_len"}。
    统计量：max_k sqrt(T) * dbar_k / sigma_k（d = 策略 - 基准，sigma_k 为 NW 标准误）；
    p 值用 Hansen 的 recentered bootstrap：每轮重抽后算 max_k sqrt(T)*(dbar*_k - dbar_k)/sigma_k，
    p = 该分布超过观测统计量的占比。p < 0.05 才算“最优策略真跑赢”。
    仅报告、不进判定。"""
    r = np.asarray(returns, float)
    if r.ndim == 1:
        r = r[:, None]
    t, n = r.shape
    if benchmark is None:
        d = r
    else:
        d = r - np.asarray(benchmark, float)[:, None]
    if t < 30 or n < 1:
        raise ValueError("SPA 须 T>=30，得到 T=%d N=%d" % (t, n))
    dbar = d.mean(axis=0)
    sigma = np.array([_nw_sd_1d(d[:, k]) for k in range(n)])
    sigma = np.where(sigma > 0, sigma, np.nan)
    with np.errstate(invalid="ignore"):
        stat = float(np.nanmax(np.sqrt(t) * dbar / sigma))
    if not np.isfinite(stat):
        raise ValueError("SPA 统计量算不出（某策略收益方差为 0）")
    if block_len is None:
        block_len = max(2, int(round(t ** (1.0 / 3.0))))
    rng = np.random.default_rng(seed)
    cnt = 0
    for _ in range(int(n_boot)):
        bi = _stationary_bootstrap_indices(t, block_len, rng)
        db = d[bi].mean(axis=0)
        with np.errstate(invalid="ignore"):
            s = float(np.nanmax(np.sqrt(t) * (db - dbar) / sigma))
        if np.isfinite(s) and s > stat:
            cnt += 1
    return {"stat": stat, "p_value": float((cnt + 1) / (int(n_boot) + 1)),
            "best_index": int(np.nanargmax(np.sqrt(t) * dbar / sigma)),
            "dbar": [float(x) for x in dbar], "sigma": [float(x) for x in sigma],
            "n_boot": int(n_boot), "block_len": int(block_len)}


# ---------- CSCV / PBO ----------
def pbo_cscv(returns_matrix, s=8, periods_per_year=252, max_combos=2000, seed=0):
    """组合对称交叉验证的 PBO（Bailey et al.，Probability of Backtest Overfitting）。

    输入：
      returns_matrix: (T, N) 数组，各试验逐期收益（列对齐、同期）；
      s: 切块数 S（默认 8 -> C(8,4)=70 个切分；S=16 -> 12,780 个切分）；
      periods_per_year: Sharpe 年化用；
      max_combos: 切分数超过此数时随机抽样（seed 固定），并在输出里注明 sampled=True。
    做法：把 T 切成 S 等块（尾部多余行丢掉）；枚举全部 C(S, S/2) 个半/半切分；
    每切分取 IS（训练半）Sharpe 最优的策略，记它在 OOS（测试半）的 Sharpe 排名分位；
    PBO = IS 优胜者排在 OOS 中位数之下（分位 < 0.5）的切分占比。
    输出 dict：{"pbo", "n_combos", "combos_total", "sampled", "s", ...}。
    目标 PBO < 0.10（更严 0.05）；仅报告、不进判定。注意 PBO 度量的是选择过程，
    不是单个策略——输入必须是 T×N 试验矩阵（见 common/build_trial_matrix.py）。"""
    r = np.asarray(returns_matrix, float)
    if r.ndim != 2:
        raise ValueError("returns_matrix 须为 (T, N)")
    t, n = r.shape
    s = int(s)
    if s < 4 or s % 2 != 0:
        raise ValueError("S 须为 >=4 的偶数")
    if t < s * 10 or n < 2:
        raise ValueError("CSCV 须 T>=%d 且 N>=2，得到 T=%d N=%d" % (s * 10, t, n))
    m = (t // s) * s
    r = r[:m]
    block = m // s
    # 每块的 (sum, sumsq, n)——IS/OOS 的 Sharpe 用块加总算，避免重复遍历
    sums = np.array([r[i * block:(i + 1) * block].sum(axis=0) for i in range(s)])
    sqs = np.array([(r[i * block:(i + 1) * block] ** 2).sum(axis=0) for i in range(s)])
    combos = list(itertools.combinations(range(s), s // 2))
    total = len(combos)
    sampled = False
    if total > max_combos:
        rng = np.random.default_rng(seed)
        pick = rng.choice(total, size=max_combos, replace=False)
        combos = [combos[i] for i in sorted(pick)]
        sampled = True

    def _sharpe(sum_, sq_, cnt):
        mean = sum_ / cnt
        var = np.maximum(sq_ / cnt - mean ** 2, 0.0)
        sd = np.sqrt(var)
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(sd > 0, mean / sd * math.sqrt(periods_per_year), np.nan)

    below = 0
    for combo in combos:
        is_idx = np.array(combo)
        oos_idx = np.array([i for i in range(s) if i not in set(combo)])
        cnt_is = len(is_idx) * block
        cnt_oos = len(oos_idx) * block
        sh_is = _sharpe(sums[is_idx].sum(axis=0), sqs[is_idx].sum(axis=0), cnt_is)
        sh_oos = _sharpe(sums[oos_idx].sum(axis=0), sqs[oos_idx].sum(axis=0), cnt_oos)
        if np.all(~np.isfinite(sh_is)):
            continue
        best = int(np.nanargmax(sh_is))
        rank = float((sh_oos < sh_oos[best]).sum()) / n  # 低于它的占比
        if rank < 0.5:
            below += 1
    used = len(combos)
    return {"pbo": float(below / used) if used else float("nan"),
            "n_combos": int(used), "combos_total": int(total),
            "sampled": bool(sampled), "s": s, "n_trials": int(n),
            "n_obs": int(m), "periods_per_year": periods_per_year}


# ---------- Walk-forward ----------
def walk_forward(strat, spy, rf=None, n_folds=4, periods_per_year=252):
    """多折 walk-forward OOS 检验（扩展窗口：每折的测试段是最后 1/n_folds 的一段，
    训练段是它之前的所有数据；此处只报告每折的 alpha，不做折内重调参——
    折设计（是否重调参、折长度）须在 PRE_REGISTER 里写死）。

    输入：strat / spy 逐期收益（等长），rf 可为 None（按 0 算）；n_folds >= 4。
    输出 dict：{"folds": [{alpha_ann, t_gate, n, start, end}...], "n_positive",
    "majority_positive": bool, "n_folds"}。每折 alpha 用 gate.alpha_test 算
    （同一 NW 滞后规则）；某折不足 30 期时抛错——折数与样本量须事先配好。
    判定建议：多数折 alpha > 0（>= n_folds//2 + 1 折）；仅报告、不进判定。"""
    import gate as _gate
    strat = np.asarray(strat, float)
    spy = np.asarray(spy, float)
    n = len(strat)
    if n != len(spy) or int(n_folds) < 4:
        raise ValueError("walk_forward 须等长序列且 n_folds>=4")
    if rf is None:
        rf = np.zeros(n)
    rf = np.asarray(rf, float)
    folds = []
    edges = [round(i * n / n_folds) for i in range(n_folds + 1)]
    for f in range(n_folds):
        a, b = edges[f], edges[f + 1]
        if b - a < 30:
            raise ValueError("第 %d 折只有 %d 期，不足 30 期" % (f, b - a))
        res = _gate.alpha_test(strat[a:b], spy[a:b], rf[a:b], periods_per_year)
        folds.append({"fold": f, "start": int(a), "end": int(b), "n": int(b - a),
                      "alpha_ann": float(res["alpha_annual"]),
                      "t_gate": float(res["t_gate"]),
                      "alpha_positive": bool(res["alpha_per_period"] > 0)})
    n_pos = sum(1 for f in folds if f["alpha_positive"])
    return {"folds": folds, "n_positive": int(n_pos),
            "majority_positive": bool(n_pos > n_folds // 2),
            "n_folds": int(n_folds)}
