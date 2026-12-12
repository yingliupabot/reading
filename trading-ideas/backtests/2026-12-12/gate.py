"""点子库合规门（v2026-12-09 起）的共用实现。Muse 和 Claude 两边都用这一份，别各写各的。

门（细则见仓库根目录 AGENT.md「合规门」；本文件只实现，不定义规则）：
  1. 全窗口：策略扣成本收益减国库券利率，对同期 SPY buy-and-hold 收益减国库券利率做回归，
     alpha 的 t 值取 OLS 与 Newey-West 两者较小的那个。
       t >= max(3.0, Bonferroni 单侧 N_eff) -> 过第一关，可记 win
       3.0 <= t < max(3.0, Bonferroni)       -> provisional（暂定 win，须补齐 DSR/SPA 等）
       2 <= t < 3                           -> 只能记「候选」（candidate），不算 win
       t < 2                                -> killed
     N_eff 不传时阈值退回 3.0（向后兼容；但新轮次必须传 n_eff）。
  2. 留出段（后 20%，日度/日内；月度 70/30，分割点事先定死）：同样的回归，
     须同时满足 alpha 点估计 > 0、alpha t_gate >= 1.0、留出段 Sharpe > 0；任一不过判 killed。
  3. FF5+Mom 二次验证（只报告、不单独杀）：全窗口与留出段各做一次 FF6 回归
     （市场因子用 Mkt-RF，不是 SPY 超额收益）；全窗口 FF alpha t < 2.0 时
     factor_tilt=true（因子 tilt，不是 alpha win），tier 本身不变，标签由调用方处理。
  4. NW 敏感性（只报告、不进判定）：Andrews 自动带宽 NW t、QS 核 t、预白化 t、
     studentized block bootstrap p 值。
  5. 成本压力测试与借券费不在 gate.py 里算（成本已 baked 进收益序列），但 evaluate()
     的输出容纳调用方传进来的 cost_sensitivity 对象；空头腿借券费 > 5%/年或不可借时，
     调用方把 has_short_leg=True 传进来，gate 直接判 killed（GC 下限 0.5%/年）。
  DSR / SPA / PBO 目前只报告、不进判定（矩阵攒够之前算不出，见 common/trials.py
  docstring）；evaluate() 输出里 dsr/spa_p/pbo 初期为 None。

标签（不影响过不过；标签规则 v2026-12-11，用户批准）：四条同时满足 ->「可替代 SPY」，否则「只当组合零件」：
  (1) 全窗口 Sharpe >= SPY Sharpe + 0.2；(2) 熊市段 Sharpe >= SPY 熊市段 Sharpe；
  (3) 没有 factor_tilt（FF 全窗口 alpha t < 2.0 即 tilt；没传 ff_factors 或 FF 回归没算成时
      factor_tilt=None，本条不拦，输出里 label_checks.factor_tilt_checked=False 留痕）；
  (4) 策略全窗口最大回撤不深于同期 SPY buy-and-hold 最大回撤（同一条逐期收益序列上复利算，
      与 common_bt.max_dd 同公式；两边回撤写在输出的 max_drawdown 里）。
  Sharpe 口径仍是 rf=0。标签只影响评级，tier（win/provisional/candidate/killed）判定一行没动。

输入防护（2026-12-11）：strat / spy / rf / ff_factors 里有 NaN 或 Inf，evaluate() 直接 raise ValueError，
  不出判定；全窗口或留出段 alpha t 算出来不是有限数（如残差方差为 0）同样 raise。
  原因：NaN 的比较全为 False；全窗口 t 是 NaN 而留出段干净且过关时，旧代码会落到最后的 else 分支被判成 win。

只依赖 numpy（+ 标准库）。用法：

    import gate
    rf = gate.load_rf_daily("_work/ff_rf_daily.csv")          # {date: 当日无风险收益(小数)}
    rf_p, filled = gate.rf_for_periods(dates, rf)              # 上一行的完整写法
    out = gate.evaluate(strat, spy, rf_p, split_index, periods_per_year=252,
                        bear_mask=bear, rf_filled=filled)      # dict，直接写进 results json
    # 零成本多空组合（收益本身已是超额）加 self_financing=True

strat / spy 是逐期简单收益（小数，策略已扣成本），等长、同日期。
"""
import csv, datetime, io, math, statistics, urllib.request, zipfile, os
import numpy as np

FF_URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip"
FRED_DTB3_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DTB3"
GATE_VERSION = "v2026-12-09"      # tier 判定版本；2026-12-11 的补丁只动标签与输入防护，判定没变
LABEL_VERSION = "v2026-12-11"     # 标签规则版本：+ factor_tilt 条件、+ 回撤不深于同期 SPY
T_WIN, T_CANDIDATE = 3.0, 2.0
HOLDOUT_T_MIN = 1.0
FF_TILT_T = 2.0
GC_BORROW_FLOOR = 0.005   # 空头腿借券费 GC 下限：0.5%/年
BORROW_KILL = 0.05        # 借券费 > 5%/年或不可借 -> killed


# ---------- 阈值 ----------
def bonferroni_one_sided(n):
    """Bonferroni 单侧 5% 门槛（正态近似）：Phi^{-1}(1 - 0.05/n)。
    N=450 -> 3.69，N=50 -> 3.09，N=20 -> 2.81（注意：规划里写的“约 2.9”不精确，
    2.9 对应的是 N≈27；此处用精确值，阈值 max(3.0, ·) 在 N=20 时仍是 3.0 binding，
    行为不受影响）。"""
    n = int(n)
    if n < 1:
        raise ValueError("n_eff 须 >= 1，得到 %r" % (n,))
    return float(statistics.NormalDist().inv_cdf(1.0 - 0.05 / n))


def win_threshold(n_eff=None):
    """全窗口 win 门槛：max(3.0, Bonferroni 单侧 N_eff)。n_eff 不传时退回 3.0。"""
    if n_eff is None:
        return T_WIN
    return max(T_WIN, bonferroni_one_sided(n_eff))


# ---------- 下载 ----------
def download_zip_text(url, timeout=60):
    """下载一个 zip（内含单个 CSV 文本文件），返回解压后的文本。
    失败时抛错，不静默返回旧数据（缓存逻辑在调用方）。"""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        z = zipfile.ZipFile(io.BytesIO(r.read()))
        return z.read(z.namelist()[0]).decode("latin-1")


def _parse_dtb3_csv(raw):
    """FRED DTB3（3 个月国库券，年化 %）-> {date: 当日无风险收益(小数)}，按 /252 折日度。
    注意：DTB3 是 3 个月票据，Ken French RF 是 1 个月票据——口径不同，仅作官网不可达时的
    应急回退，调用方须在结果里写明 rf_source。"""
    out = {}
    for row in csv.reader(io.StringIO(raw)):
        if len(row) >= 2 and len(row[0].strip()) == 10 and row[0].strip()[4] == "-":
            try:
                v = float(row[1])
            except ValueError:
                continue
            d = datetime.datetime.strptime(row[0].strip(), "%Y-%m-%d").date()
            out[d] = v / 100.0 / 252.0
    if len(out) < 5000:
        raise RuntimeError("DTB3 文件解析出的行数不对：%d" % len(out))
    return out


# ---------- 无风险利率 ----------
def load_rf_daily_with_source(cache_path=None, url=FF_URL):
    """返回 ({date: 小数收益}, source)。source ∈ {"cache", "dartmouth", "fred-dtb3"}。
    顺序：缓存优先（有缓存就不下载）；否则官网直下；官网不可达时回退 FRED DTB3/252
    （整段都用 DTB3，不是只拼 2021-11-30 之后——没有可验证的 Ken French GitHub 镜像 URL，
    0450 轮 make_rf.py 的拼接做法读的是本机文件，不是 URL，所以此处不硬编一个未验证的
    镜像地址；DTB3 回退须在结果里写明 rf_source）。
    缓存缺失且下载全部失败时抛错，不静默用旧数据。"""
    if cache_path and os.path.exists(cache_path):
        raw = open(cache_path, encoding="latin-1").read()
        return _parse_ff_rf(raw), "cache"
    try:
        raw = download_zip_text(url)
    except Exception as e:
        try:
            req = urllib.request.Request(FRED_DTB3_URL, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return _parse_dtb3_csv(r.read().decode("utf-8", "replace")), "fred-dtb3"
        except Exception:
            raise RuntimeError("Ken French 官网与 FRED DTB3 回退均不可达（官网错误：%r）" % (e,))
    if cache_path:
        open(cache_path, "w", encoding="latin-1").write(raw)
    return _parse_ff_rf(raw), "dartmouth"


def _parse_ff_rf(raw):
    """Ken French 日度文件第 5 列（RF，%）-> {date: 小数收益}。"""
    out = {}
    for row in csv.reader(io.StringIO(raw)):
        if len(row) >= 5 and row[0].strip().isdigit() and len(row[0].strip()) == 8:
            d = datetime.datetime.strptime(row[0].strip(), "%Y%m%d").date()
            out[d] = float(row[4]) / 100.0
    if len(out) < 5000:
        raise RuntimeError("RF 文件解析出的行数不对：%d" % len(out))
    return out


def load_rf_daily(cache_path=None, url=FF_URL):
    """Ken French 日度 RF（1 个月国库券，按交易日）。返回 {date: 小数收益}。免费、无需 key。
    该文件通常滞后一两个月；rf_for_periods 会用最后一个值往后补，并在结果里报补了多少期。
    官网不可达时回退 FRED DTB3/252（见 load_rf_daily_with_source）。"""
    rf, _source = load_rf_daily_with_source(cache_path, url)
    return rf


def rf_for_periods(dates, rf_daily, first_period_days=None):
    """把日度 RF 复利到策略的每一期。dates 是每期期末日期（date，升序）。
    第 i 期覆盖 (dates[i-1], dates[i]]；第一期没有前一个日期，按 first_period_days
    （默认取其余各期间隔的中位数）往前推。返回 (np.array, 补值的期数)。
    滞后处理：文件最后一个日期之后的交易日用最后一个日度值补（last-value 补），
    因子加载器（common/factors.py）用同一规则。"""
    dates = [d.date() if isinstance(d, datetime.datetime) else d for d in dates]
    keys = sorted(rf_daily)
    last_d, last_v = keys[-1], rf_daily[keys[-1]]
    gaps = [(dates[i] - dates[i - 1]).days for i in range(1, len(dates))]
    if first_period_days is None:
        first_period_days = int(np.median(gaps)) if gaps else 1
    import bisect
    out, filled = [], 0
    for i, d in enumerate(dates):
        start = dates[i - 1] if i else d - datetime.timedelta(days=first_period_days)
        lo, hi = bisect.bisect_right(keys, start), bisect.bisect_right(keys, d)
        g = 1.0
        for k in keys[lo:hi]:
            g *= 1.0 + rf_daily[k]
        if d > last_d:  # 文件之后的日子：用最后一个日度值，按工作日数补
            s = max(start, last_d)
            n = sum(1 for j in range(1, (d - s).days + 1)
                    if (s + datetime.timedelta(days=j)).weekday() < 5)
            g *= (1.0 + last_v) ** n
            filled += 1
        out.append(g - 1.0)
    return np.array(out), filled


# ---------- 回归 ----------
def nw_lag(n):
    return int(math.floor(4.0 * (n / 100.0) ** (2.0 / 9.0)))


def _ols_nw(X, y, lag=None):
    """OLS + Bartlett 核 Newey-West（滞后默认 nw_lag(n)）。X 含截距列。
    返回 (b, t_ols, t_nw, lag, se_ols_alpha, se_nw_alpha)。alpha 是第 0 个系数。"""
    n, k1 = X.shape
    if lag is None:
        lag = nw_lag(n)
    XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ X.T @ y
    e = y - X @ b
    s2 = float(e @ e) / (n - k1)
    se_ols = math.sqrt(s2 * XtX_inv[0, 0])
    Xe = X * e[:, None]
    S = Xe.T @ Xe
    for l in range(1, lag + 1):
        w = 1.0 - l / (lag + 1.0)
        G = Xe[l:].T @ Xe[:-l]
        S += w * (G + G.T)
    V = XtX_inv @ S @ XtX_inv
    se_nw = math.sqrt(max(V[0, 0], 0.0))
    t_ols = float(b[0] / se_ols) if se_ols > 0 else float("nan")
    t_nw = float(b[0] / se_nw) if se_nw > 0 else float("nan")
    return b, t_ols, t_nw, lag, se_ols, se_nw


def _hac_t(X, y, b, weights):
    """用给定的滞后权重 weights[l]（l=0..L，weights[0]=1）算 Bartlett/QS 型 HAC t（alpha 系数）。
    weights 由调用方按核函数给；返回 (t, V00)。"""
    n = len(y)
    e = y - X @ b
    XtX_inv = np.linalg.inv(X.T @ X)
    Xe = X * e[:, None]
    S = Xe.T @ Xe
    for l in range(1, len(weights)):
        w = weights[l]
        if w == 0.0:
            continue
        G = Xe[l:].T @ Xe[:-l]
        S += w * (G + G.T)
    V = XtX_inv @ S @ XtX_inv
    se = math.sqrt(max(V[0, 0], 0.0))
    return (float(b[0] / se) if se > 0 else float("nan")), float(V[0, 0])


def _andrews_alpha(Xe, kernel="bartlett"):
    """Andrews (1991) AR(1) plug-in 的 alpha(q)：每列得分序列拟合带截距 AR(1)，
    按 arch / sandwich::bwAndrews 的公式汇总（等权）。
    Bartlett: alpha(1) = sum 4 rho^2 sig^4 / ((1-rho)^6 (1+rho)^2) / sum sig^4/(1-rho)^4；
    QS:       alpha(2) = sum 4 rho^2 sig^4 / (1-rho)^8          / sum sig^4/(1-rho)^4。
    拟合失败或 |rho|>=1 的列跳过；全跳过时返回 None。"""
    num, den = 0.0, 0.0
    for a in range(Xe.shape[1]):
        u = Xe[:, a]
        if len(u) < 10 or float(u.var()) == 0.0:
            continue
        u0, u1 = u[1:], u[:-1]
        xm = u1.mean()
        denom = float(((u1 - xm) ** 2).sum())
        if denom == 0.0:
            continue
        rho = float(((u1 - xm) * (u0 - u0.mean())).sum() / denom)
        if not (-0.999 < rho < 0.999):
            continue
        resid = (u0 - u0.mean()) - rho * (u1 - xm)
        sig2 = float(resid @ resid) / max(len(resid) - 1, 1)
        if sig2 <= 0:
            continue
        if kernel == "bartlett":
            num += 4 * rho ** 2 * sig2 ** 2 / ((1 - rho) ** 6 * (1 + rho) ** 2)
        else:
            num += 4 * rho ** 2 * sig2 ** 2 / (1 - rho) ** 8
        den += sig2 ** 2 / (1 - rho) ** 4
    if den == 0.0 or num <= 0.0:
        return None
    return num / den


def _qs_weights(bandwidth, n):
    """Quadratic Spectral 核权重 w_l（l=0..L），L=min(n-1, ceil(bandwidth))。
    k(x) = 25/(12 pi^2 x^2) * (sin(6 pi x/5)/(6 pi x/5) - cos(6 pi x/5))，x=l/b。"""
    b = max(bandwidth, 1e-9)
    L = min(n - 1, int(math.ceil(b)))
    w = [1.0]
    for l in range(1, L + 1):
        x = l / b
        arg = 6 * math.pi * x / 5.0
        k = 25.0 / (12 * math.pi ** 2 * x ** 2) * (math.sin(arg) / arg - math.cos(arg))
        w.append(float(k))
    return w


def nw_sensitivity(X, y, n_boot=199, seed=0):
    """NW 敏感性（仅报告，不进判定）。X 含截距列，y 为超额收益。
    返回 dict：andrews 带宽/滞后与 t、QS 核 t、预白化 t（Andrews & Monahan 1992，
    简化版：每列得分序列单独 AR(1) 预白化 + Bartlett 核 + 再着色）、studentized
    circular block bootstrap p 值（双侧，Politis & Romano 1994）。
    任一子项算不出时对应值为 None，绝不抛错。"""
    n = len(y)
    out = {"andrews_bandwidth": None, "andrews_lag": None, "t_andrews": None,
           "qs_bandwidth": None, "t_qs": None, "t_prewhitened": None,
           "block_bootstrap_p": None, "block_bootstrap_B": int(n_boot),
           "block_length": max(2, int(round(n ** (1.0 / 3.0))))}
    try:
        XtX_inv = np.linalg.inv(X.T @ X)
        b = XtX_inv @ X.T @ y
        e = y - X @ b
        Xe = X * e[:, None]
        a1 = _andrews_alpha(Xe, "bartlett")
        if a1 is not None:
            bw = 1.1447 * (a1 * n) ** (1.0 / 3.0)
            lag = max(0, int(round(bw)) - 1)
            lag = min(lag, n - 1)
            w = [1.0] + [1.0 - l / (lag + 1.0) for l in range(1, lag + 1)]
            t, _ = _hac_t(X, y, b, w)
            out.update({"andrews_bandwidth": float(bw), "andrews_lag": int(lag),
                        "t_andrews": float(t)})
        a2 = _andrews_alpha(Xe, "qs")
        if a2 is not None:
            bw = 1.3221 * (a2 * n) ** (1.0 / 5.0)
            t, _ = _hac_t(X, y, b, _qs_weights(bw, n))
            out.update({"qs_bandwidth": float(bw), "t_qs": float(t)})
        # 预白化：每列得分 AR(1) 白化 -> Bartlett HAC -> 再着色 D S* D'，D=diag(1/(1-rho))
        try:
            rhos, uw = [], []
            for a in range(Xe.shape[1]):
                u = Xe[:, a]
                u0, u1 = u[1:], u[:-1]
                xm = u1.mean()
                denom = float(((u1 - xm) ** 2).sum())
                rho = float(((u1 - xm) * (u0 - u0.mean())).sum() / denom) if denom else 0.0
                rho = max(-0.9, min(0.9, rho))
                rhos.append(rho)
                uw.append(np.concatenate([[u[0]], u[1:] - rho * u[:-1]]))
            Uw = np.column_stack(uw)
            L = nw_lag(n)
            S = Uw.T @ Uw
            for l in range(1, L + 1):
                w = 1.0 - l / (L + 1.0)
                G = Uw[l:].T @ Uw[:-l]
                S += w * (G + G.T)
            D = np.diag([1.0 / (1.0 - r) for r in rhos])
            S = D @ S @ D.T
            V = XtX_inv @ S @ XtX_inv
            se = math.sqrt(max(V[0, 0], 0.0))
            out["t_prewhitened"] = float(b[0] / se) if se > 0 else None
        except Exception:
            pass
        # studentized circular block bootstrap：原假设 alpha=0 下的 p 值。
        # 做法（标准残差 bootstrap）：无截距的约束拟合得 b_r；y* = X1·b_r + e*，
        # e* 是去均值后的无约束残差的块重抽；每轮重算 studentized t*；p = |t*|>=|t_obs| 的占比。
        # 注意：直接重抽 (y, X) 行会保留原 alpha，p 会恒约 0.5——此处不用那种做法。
        try:
            rng = np.random.default_rng(seed)
            _, t_ols, t_nw, lag0, _, _ = _ols_nw(X, y)
            t_obs = min(t_ols, t_nw)
            X1 = X[:, 1:]
            b_r = np.linalg.inv(X1.T @ X1) @ X1.T @ y
            e_c = e - e.mean()
            Lb = out["block_length"]
            idx = np.arange(n)
            cnt = 0
            for _ in range(int(n_boot)):
                pieces, got = [], 0
                while got < n:
                    s0 = int(rng.integers(0, n))
                    ln = int(rng.geometric(1.0 / Lb))
                    take = [(s0 + j) % n for j in range(min(ln, n - got))]
                    pieces.extend(take)
                    got += len(take)
                bi = idx[pieces[:n]]
                y_star = X1 @ b_r + e_c[bi]
                try:
                    _, tb_ols, tb_nw, _, _, _ = _ols_nw(X, y_star, lag=lag0)
                    tb = min(tb_ols, tb_nw)
                except Exception:
                    continue
                if abs(tb) >= abs(t_obs):
                    cnt += 1
            out["block_bootstrap_p"] = float((cnt + 1) / (int(n_boot) + 1))
        except Exception:
            pass
    except Exception:
        pass
    return out


def alpha_test(strat, spy, rf=None, periods_per_year=252):
    """(strat - rf) = alpha + beta * (spy - rf) + e。rf=None 时按 0 算（只用于和旧数字对账）。"""
    y = np.asarray(strat, float); x = np.asarray(spy, float)
    if rf is not None:
        r = np.asarray(rf, float); y = y - r; x = x - r
    n = len(y)
    if n != len(x) or n < 30:
        raise ValueError("序列长度不对：%d / %d" % (n, len(x)))
    X = np.column_stack([np.ones(n), x])
    b, t_ols, t_nw, L, _se_o, _se_n = _ols_nw(X, y)
    return {
        "n": n, "alpha_per_period": float(b[0]), "alpha_annual": float(b[0] * periods_per_year),
        "beta": float(b[1]), "corr": float(np.corrcoef(y, x)[0, 1]),
        "t_ols": float(t_ols), "t_nw": float(t_nw), "nw_lag": L,
        "t_gate": float(min(t_ols, t_nw)),
        "excess_over_tbill": rf is not None,
    }


def alpha_test_multi(y_excess, X_excess, periods_per_year=252, factor_names=None):
    """多回归元 alpha 回归：y_excess = alpha + X_excess @ betas + e。
    y_excess / X_excess 须已是超额收益（调用方先减 rf；因子列本身就是超额收益，
    如 Mkt-RF、SMB、HML、RMW、CMA、Mom）。factor_names 给列名时 betas 按名返回。
    返回 alpha（每期/年化）、betas、t_ols/t_nw/t_gate（alpha 系数）、nw_lag、n、k。"""
    y = np.asarray(y_excess, float)
    Xf = np.asarray(X_excess, float)
    if Xf.ndim == 1:
        Xf = Xf[:, None]
    n, k = Xf.shape
    if n != len(y) or n < 30 or k < 1:
        raise ValueError("序列长度不对：n=%d k=%d" % (n, k))
    X = np.column_stack([np.ones(n), Xf])
    b, t_ols, t_nw, L, _se_o, _se_n = _ols_nw(X, y)
    names = list(factor_names) if factor_names else ["f%d" % i for i in range(k)]
    if len(names) != k:
        raise ValueError("factor_names 长度 %d 与回归元数 %d 不符" % (len(names), k))
    return {
        "n": n, "k": k, "alpha_per_period": float(b[0]),
        "alpha_annual": float(b[0] * periods_per_year),
        "betas": {nm: float(v) for nm, v in zip(names, b[1:])},
        "beta": [float(v) for v in b[1:]],
        "t_ols": float(t_ols), "t_nw": float(t_nw), "nw_lag": L,
        "t_gate": float(min(t_ols, t_nw)),
    }


def alpha_test_ff6(strat, factors, rf=None, periods_per_year=252, self_financing=False):
    """FF5+Mom 六因子回归：(strat - rf) = alpha + b_mkt*(Mkt-RF) + b_smb*SMB
    + b_hml*HML + b_rmw*RMW + b_cma*CMA + b_mom*Mom + e。
    factors：dict，键为 "Mkt-RF","SMB","HML","RMW","CMA","Mom"（值是小数超额收益，
    与 strat 等长对齐），或 (n, 6) 数组（列序即上述顺序）。
    市场因子用 Mkt-RF（不是 SPY 超额收益），这一点写死在回归里。
    self_financing=True：零成本多空组合，策略一侧不扣 rf（与 evaluate() 同规则）。"""
    names = ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "Mom"]
    if isinstance(factors, dict):
        missing = [nm for nm in names if nm not in factors]
        if missing:
            raise ValueError("FF 因子缺列：%s" % (missing,))
        Xf = np.column_stack([np.asarray(factors[nm], float) for nm in names])
    else:
        Xf = np.asarray(factors, float)
        if Xf.ndim != 2 or Xf.shape[1] != 6:
            raise ValueError("factors 数组须为 (n, 6)，列序 Mkt-RF/SMB/HML/RMW/CMA/Mom")
    y = np.asarray(strat, float)
    if rf is not None:
        r = np.asarray(rf, float)
        y = y if self_financing else y - r
    return alpha_test_multi(y, Xf, periods_per_year, factor_names=names)


def sharpe(r, periods_per_year):
    r = np.asarray(r, float)
    sd = r.std(ddof=1)
    return float(r.mean() / sd * math.sqrt(periods_per_year)) if sd > 0 else float("nan")


def _as_factor_arrays(ff_factors, n):
    """evaluate() 的 ff_factors 入参归一化：dict {名: 数组} 或 (n, k) 数组 + factor_names。
    dict 里若含 FF6 六个标准名，只取这六列（按 Mkt-RF/SMB/HML/RMW/CMA/Mom 顺序，
    忽略多余的 RF 等列）；否则全取。返回 (dict, names) 或 (None, None)。"""
    if ff_factors is None:
        return None, None
    if isinstance(ff_factors, dict):
        names6 = ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "Mom"]
        if all(nm in ff_factors for nm in names6):
            d = {nm: np.asarray(ff_factors[nm], float) for nm in names6}
        else:
            d = {k: np.asarray(v, float) for k, v in ff_factors.items()}
        for k, v in d.items():
            if len(v) != n:
                raise ValueError("FF 因子 %s 长度 %d 与序列 %d 不符" % (k, len(v), n))
        return d, list(d.keys())
    a = np.asarray(ff_factors, float)
    if a.ndim != 2 or a.shape[0] != n:
        raise ValueError("ff_factors 须为 dict 或 (n, k) 数组")
    return None, a


def max_drawdown(rets):
    """逐期简单收益复利后的最大回撤（负数或 0）。与 common_bt.max_dd 同公式。"""
    w = np.cumprod(1.0 + np.asarray(rets, float))
    peak = np.maximum.accumulate(w)
    return float(np.min(w / peak - 1.0))


def _require_finite(name, arr):
    """输入里有 NaN/Inf 直接报错，不出判定（2026-12-11）。"""
    a = np.asarray(arr, float)
    bad = ~np.isfinite(a)
    if bad.any():
        first = np.argwhere(bad)[0].tolist()
        raise ValueError("gate.evaluate 输入 %s 含 NaN/Inf：共 %d 个，第一个在下标 %s。"
                         "不出判定——先修输入。" % (name, int(bad.sum()), first))


# ---------- 判定 ----------
def evaluate(strat, spy, rf, split_index, periods_per_year=252, bear_mask=None, rf_filled=0,
             self_financing=False, n_eff=None, ff_factors=None, factor_names=None,
             holdout_t_min=HOLDOUT_T_MIN, sensitivity=True, cost_sensitivity=None,
             turnover_per_year=None, cost_bps=None, borrow_fee_ann=None,
             has_short_leg=False, short_available=True, rf_source=None):
    """split_index：留出段第一期的下标（动手前定死）。bear_mask：熊市段布尔数组（可为 None）。
    self_financing=True：策略是零成本多空组合（收益本身已是超额），策略一侧不扣 rf，只扣 SPY 一侧。
    占用本金的策略（含持现金、持债的时段）一律 False。
    n_eff：试验家族数（语义家族数近似，或收益相关 >0.8 聚类后的家族数）；不传时 win 门槛退回 3.0。
    ff_factors：FF5+Mom 超额因子（dict {名: 数组} 或 (n, k) 数组 + factor_names），与序列对齐；
      不传时 ff=None、factor_tilt=None。留出段 FF alpha 只报告、不判定。
    holdout_t_min：留出段 alpha t_gate 下限（默认 1.0）。
    sensitivity：是否算 NW 敏感性输出（仅报告）。
    cost_sensitivity：调用方传进来的压力测试对象（每档 {t_gate, tier, ...}），原样写进输出。
    turnover_per_year + cost_bps：同时给时算年化成本拖累 cost_drag_bps_per_year。
    borrow_fee_ann / has_short_leg / short_available：空头腿借券费钩子；有空头腿且费率
      > 5%/年或不可借时直接判 killed（GC 下限 0.5%/年由调用方在计提时执行）。
    rf_source：RF 来源字符串（"cache"/"dartmouth"/"fred-dtb3"），写进输出备查。"""
    strat = np.asarray(strat, float); spy = np.asarray(spy, float); rf = np.asarray(rf, float)
    # 输入防护（2026-12-11）：NaN/Inf 直接 raise，不出判定
    _require_finite("strat", strat); _require_finite("spy", spy); _require_finite("rf", rf)
    if ff_factors is not None:
        if isinstance(ff_factors, dict):
            for _k, _v in ff_factors.items():
                _require_finite("ff_factors[%s]" % (_k,), _v)
        else:
            _require_finite("ff_factors", ff_factors)
    y = strat + rf if self_financing else strat   # alpha_test 内部会统一减 rf
    full = alpha_test(y, spy, rf, periods_per_year)
    ho = alpha_test(y[split_index:], spy[split_index:], rf[split_index:], periods_per_year)
    t = full["t_gate"]
    if not (math.isfinite(t) and math.isfinite(ho["t_gate"])):
        raise ValueError("alpha t 值不是有限数（全窗口 %r，留出段 %r）：输入退化（如残差方差为 0），"
                         "不出判定。" % (t, ho["t_gate"]))
    t_win = win_threshold(n_eff)
    bonf = bonferroni_one_sided(n_eff) if n_eff is not None else None
    seg = {}

    def put(name, m):
        # 新门（v2026-12-09）下没有按段的门：分段只与 SPY 比，gate 记为 spy_sharpe，
        # 并打 vs_spy 标记，供 index.html 的 fromField 走「对 SPY」渲染（不当判词）。
        seg[name] = {"n": int(m.sum()), "sharpe": sharpe(strat[m], periods_per_year),
                     "spy_sharpe": sharpe(spy[m], periods_per_year),
                     "gate": sharpe(spy[m], periods_per_year)}
    idx = np.arange(len(strat))
    put("screen", idx < split_index); put("holdout", idx >= split_index); put("full", idx >= 0)
    seg["gate_version"] = GATE_VERSION
    seg["vs_spy"] = True
    if bear_mask is not None:
        bm = np.asarray(bear_mask, bool)
        put("bear", bm); put("non_bear", ~bm)
    # 标签在 FF 回归之后算（要用 factor_tilt），见下方「标签」一段
    ho_sharpe = seg["holdout"]["sharpe"]
    if has_short_leg and (not short_available or
                          (borrow_fee_ann is not None and borrow_fee_ann > BORROW_KILL)):
        if not short_available:
            tier, reason = "killed", "空头腿不可借（IBKR 无可借券）"
        else:
            tier, reason = "killed", "空头腿借券费年化 %.1f%%，超过 5%% 上限" % (borrow_fee_ann * 100)
    elif t < T_CANDIDATE:
        tier, reason = "killed", "全窗口 alpha t 值 %.2f，离 2 差 %.2f" % (t, T_CANDIDATE - t)
    elif ho["alpha_per_period"] <= 0:
        tier, reason = "killed", "留出段 alpha 年化 %.2f%%，不为正" % (ho["alpha_annual"] * 100)
    elif ho["t_gate"] < holdout_t_min:
        tier, reason = ("killed", "留出段 alpha t 值 %.2f，低于 %.1f（alpha 年化 %.2f%%）"
                        % (ho["t_gate"], holdout_t_min, ho["alpha_annual"] * 100))
    elif not (ho_sharpe > 0):
        tier, reason = ("killed", "留出段 Sharpe %.2f，不为正（alpha 年化 %.2f%%，t=%.2f）"
                        % (ho_sharpe, ho["alpha_annual"] * 100, ho["t_gate"]))
    elif t < t_win:
        if t >= T_WIN:
            tier, reason = ("provisional", "全窗口 alpha t 值 %.2f ≥ 3 但低于 Bonferroni 门 %.2f"
                            "（N_eff=%s），离门差 %.2f；须补齐 DSR/SPA 后才能升 win"
                            % (t, t_win, n_eff, t_win - t))
        else:
            tier, reason = "candidate", "全窗口 alpha t 值 %.2f，在 2 到 3 之间，离 3 差 %.2f" % (t, T_WIN - t)
    else:
        tier, reason = ("win", "全窗口 alpha t 值 %.2f ≥ %.2f（N_eff=%s），留出段 alpha 年化 %.2f%%、"
                        "t=%.2f、Sharpe=%.2f" % (t, t_win, n_eff, ho["alpha_annual"] * 100,
                                                 ho["t_gate"], ho_sharpe))
    # FF6 回归：全窗口与留出段各一次；留出段只报告。factor_tilt 只看全窗口。
    # 注意：本函数里的 y 已是 self_financing 调整过的（self_financing 时 y=strat+rf），
    # 所以超额策略收益在两种情况下都是 y - rf（alpha_test 内部也是这么减的）。
    ff_out, factor_tilt = None, None
    if ff_factors is not None:
        try:
            y_exc = y - rf
            if isinstance(ff_factors, dict):
                fdict, names = _as_factor_arrays(ff_factors, len(y_exc))
                Xf = np.column_stack([fdict[nm] for nm in names])
                ff_full = alpha_test_multi(y_exc, Xf,
                                           periods_per_year, factor_names=names)
                ff_ho = alpha_test_multi(y_exc[split_index:],
                                         Xf[split_index:], periods_per_year,
                                         factor_names=names)
            else:
                Xf = np.asarray(ff_factors, float)
                names = list(factor_names) if factor_names else ["f%d" % i for i in range(Xf.shape[1])]
                ff_full = alpha_test_multi(y_exc, Xf,
                                           periods_per_year, factor_names=names)
                ff_ho = alpha_test_multi(y_exc[split_index:],
                                         Xf[split_index:], periods_per_year,
                                         factor_names=names)
            factor_tilt = bool(ff_full["t_gate"] < FF_TILT_T)
            ff_out = {"ff_alpha_ann": ff_full["alpha_annual"], "ff_alpha_t": ff_full["t_gate"],
                      "ff_alpha_t_ols": ff_full["t_ols"], "ff_alpha_t_nw": ff_full["t_nw"],
                      "betas": ff_full["betas"], "factor_names": names,
                      "holdout": {"ff_alpha_ann": ff_ho["alpha_annual"],
                                  "ff_alpha_t": ff_ho["t_gate"],
                                  "ff_alpha_t_ols": ff_ho["t_ols"],
                                  "ff_alpha_t_nw": ff_ho["t_nw"],
                                  "betas": ff_ho["betas"]},
                      "factor_tilt": factor_tilt,
                      "note": "留出段 FF alpha 只报告、不判定；FF alpha t<2.0 为 factor tilt"}
        except Exception as e:  # 因子对不齐时不让整个判定炸掉，但要留痕
            ff_out = {"error": "FF 回归未算：%r" % (e,)}
    # 标签（规则 v2026-12-11；只影响评级，不影响 tier）：
    #   Sharpe 两条 + 没有 factor_tilt + 最大回撤不深于同期 SPY，四条全过才是「可替代 SPY」。
    #   回撤在全窗口、同一条逐期序列上算，没传 bear_mask 时也照算照报。
    mdd_s, mdd_b = max_drawdown(strat), max_drawdown(spy)
    max_dd_out = {"strategy": mdd_s, "spy": mdd_b,
                  "strategy_not_deeper_than_spy": bool(mdd_s >= mdd_b)}
    label, label_checks = None, None
    if bear_mask is not None:
        label_checks = {
            "sharpe_full_ge_spy_plus_0.2": bool(seg["full"]["sharpe"] >= seg["full"]["spy_sharpe"] + 0.2),
            "sharpe_bear_ge_spy_bear": bool(seg["bear"]["sharpe"] >= seg["bear"]["spy_sharpe"]),
            "no_factor_tilt": bool(factor_tilt is not True),
            "factor_tilt_checked": bool(factor_tilt is not None),
            "max_dd_not_deeper_than_spy": bool(mdd_s >= mdd_b)}
        replace_ok = (label_checks["sharpe_full_ge_spy_plus_0.2"]
                      and label_checks["sharpe_bear_ge_spy_bear"]
                      and label_checks["no_factor_tilt"]
                      and label_checks["max_dd_not_deeper_than_spy"])
        label = "可替代 SPY" if replace_ok else "只当组合零件"
    # NW 敏感性（仅报告）
    sens = None
    if sensitivity:
        try:
            yy = y - rf
            X = np.column_stack([np.ones(len(yy)), np.asarray(spy, float) - rf])
            sens = nw_sensitivity(X, yy)
        except Exception:
            sens = None
    cost_drag = None
    if turnover_per_year is not None and cost_bps is not None:
        cost_drag = float(turnover_per_year) * float(cost_bps)
    return {"gate_version": GATE_VERSION, "tier": tier, "reason": reason, "label": label,
            "label_version": LABEL_VERSION, "label_checks": label_checks,
            "max_drawdown": max_dd_out,
            "full": full, "holdout": ho, "segments": seg, "rf_periods_filled": int(rf_filled),
            "sharpe_convention": "rf=0", "self_financing": bool(self_financing),
            "n_eff": n_eff, "bonferroni_threshold": bonf, "win_threshold": float(t_win),
            "ff": ff_out, "factor_tilt": factor_tilt,
            "nw_sensitivity": sens, "dsr": None, "spa_p": None, "pbo": None,
            "dsr_note": "DSR/SPA/PBO 未算：试验收益矩阵尚未攒够，仅报告、不进判定（见 common/trials.py）",
            "cost_sensitivity": cost_sensitivity,
            "cost_drag_bps_per_year": cost_drag,
            "turnover_per_year": turnover_per_year, "cost_bps": cost_bps,
            "borrow_fee_ann": borrow_fee_ann, "has_short_leg": bool(has_short_leg),
            "short_available": bool(short_available), "rf_source": rf_source}
