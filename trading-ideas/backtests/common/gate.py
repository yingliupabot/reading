"""点子库合规门（2026-12-08 起）的共用实现。Muse 和 Claude 两边都用这一份，别各写各的。

门（细则见仓库根目录 AGENT.md「合规门」）：
  1. 全窗口：策略扣成本收益减国库券利率，对同期 SPY buy-and-hold 收益减国库券利率做回归，
     alpha 的 t 值取 OLS 与 Newey-West 两者较小的那个。
       t >= 3            -> 过第一关，可记 win
       2 <= t < 3        -> 只能记「候选」（candidate），不算 win
       t < 2             -> killed
  2. 留出段（后 20%，分割点事先定死）：同样的回归，alpha 点估计 > 0 才过；<= 0 判 killed。
标签（不影响过不过）：全窗口 Sharpe >= SPY Sharpe + 0.2 且熊市段 Sharpe >= SPY 熊市段 Sharpe
  ->「可替代 SPY」，否则「只当组合零件」。Sharpe 口径仍是 rf=0。

只依赖 numpy。用法：

    import gate
    rf = gate.load_rf_daily("_work/ff_rf_daily.csv")          # {date: 当日无风险收益(小数)}
    rf_p, filled = gate.rf_for_periods(dates, rf)              # 上一行的完整写法
    out = gate.evaluate(strat, spy, rf_p, split_index, periods_per_year=252,
                        bear_mask=bear, rf_filled=filled)      # dict，直接写进 results json
    # 零成本多空组合（收益本身已是超额）加 self_financing=True

strat / spy 是逐期简单收益（小数，策略已扣成本），等长、同日期。
"""
import csv, datetime, io, math, urllib.request, zipfile, os
import numpy as np

FF_URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip"
T_WIN, T_CANDIDATE = 3.0, 2.0


# ---------- 无风险利率 ----------
def load_rf_daily(cache_path=None, url=FF_URL):
    """Ken French 日度 RF（1 个月国库券，按交易日）。返回 {date: 小数收益}。免费、无需 key。
    该文件通常滞后一两个月；rf_for_periods 会用最后一个值往后补，并在结果里报补了多少期。"""
    raw = None
    if cache_path and os.path.exists(cache_path):
        raw = open(cache_path, encoding="latin-1").read()
    else:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            z = zipfile.ZipFile(io.BytesIO(r.read()))
            raw = z.read(z.namelist()[0]).decode("latin-1")
        if cache_path:
            open(cache_path, "w", encoding="latin-1").write(raw)
    out = {}
    for row in csv.reader(io.StringIO(raw)):
        if len(row) >= 5 and row[0].strip().isdigit() and len(row[0].strip()) == 8:
            d = datetime.datetime.strptime(row[0].strip(), "%Y%m%d").date()
            out[d] = float(row[4]) / 100.0
    if len(out) < 5000:
        raise RuntimeError("RF 文件解析出的行数不对：%d" % len(out))
    return out


def rf_for_periods(dates, rf_daily, first_period_days=None):
    """把日度 RF 复利到策略的每一期。dates 是每期期末日期（date，升序）。
    第 i 期覆盖 (dates[i-1], dates[i]]；第一期没有前一个日期，按 first_period_days
    （默认取其余各期间隔的中位数）往前推。返回 (np.array, 补值的期数)。"""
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


def alpha_test(strat, spy, rf=None, periods_per_year=252):
    """(strat - rf) = alpha + beta * (spy - rf) + e。rf=None 时按 0 算（只用于和旧数字对账）。"""
    y = np.asarray(strat, float); x = np.asarray(spy, float)
    if rf is not None:
        r = np.asarray(rf, float); y = y - r; x = x - r
    n = len(y)
    if n != len(x) or n < 30:
        raise ValueError("序列长度不对：%d / %d" % (n, len(x)))
    X = np.column_stack([np.ones(n), x])
    XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ X.T @ y
    e = y - X @ b
    s2 = float(e @ e) / (n - 2)
    se_ols = math.sqrt(s2 * XtX_inv[0, 0])
    L = nw_lag(n)
    Xe = X * e[:, None]
    S = Xe.T @ Xe
    for l in range(1, L + 1):
        w = 1.0 - l / (L + 1.0)
        G = Xe[l:].T @ Xe[:-l]
        S += w * (G + G.T)
    V = XtX_inv @ S @ XtX_inv
    se_nw = math.sqrt(V[0, 0])
    return {
        "n": n, "alpha_per_period": float(b[0]), "alpha_annual": float(b[0] * periods_per_year),
        "beta": float(b[1]), "corr": float(np.corrcoef(y, x)[0, 1]),
        "t_ols": float(b[0] / se_ols), "t_nw": float(b[0] / se_nw), "nw_lag": L,
        "t_gate": float(min(b[0] / se_ols, b[0] / se_nw)),
        "excess_over_tbill": rf is not None,
    }


def sharpe(r, periods_per_year):
    r = np.asarray(r, float)
    sd = r.std(ddof=1)
    return float(r.mean() / sd * math.sqrt(periods_per_year)) if sd > 0 else float("nan")


# ---------- 判定 ----------
def evaluate(strat, spy, rf, split_index, periods_per_year=252, bear_mask=None, rf_filled=0,
             self_financing=False):
    """split_index：留出段第一期的下标（动手前定死）。bear_mask：熊市段布尔数组（可为 None）。
    self_financing=True：策略是零成本多空组合（收益本身已是超额），策略一侧不扣 rf，只扣 SPY 一侧。
    占用本金的策略（含持现金、持债的时段）一律 False。"""
    strat = np.asarray(strat, float); spy = np.asarray(spy, float); rf = np.asarray(rf, float)
    y = strat + rf if self_financing else strat   # alpha_test 内部会统一减 rf
    full = alpha_test(y, spy, rf, periods_per_year)
    ho = alpha_test(y[split_index:], spy[split_index:], rf[split_index:], periods_per_year)
    t = full["t_gate"]
    ho_ok = ho["alpha_per_period"] > 0
    if t < T_CANDIDATE:
        tier, reason = "killed", "全窗口 alpha t 值 %.2f，离 2 差 %.2f" % (t, T_CANDIDATE - t)
    elif not ho_ok:
        tier, reason = "killed", "留出段 alpha 年化 %.2f%%，不为正" % (ho["alpha_annual"] * 100)
    elif t < T_WIN:
        tier, reason = "candidate", "全窗口 alpha t 值 %.2f，在 2 到 3 之间，离 3 差 %.2f" % (t, T_WIN - t)
    else:
        tier, reason = "win", "全窗口 alpha t 值 %.2f ≥ 3，留出段 alpha 为正" % t
    seg = {}
    def put(name, m):
        seg[name] = {"n": int(m.sum()), "sharpe": sharpe(strat[m], periods_per_year),
                     "spy_sharpe": sharpe(spy[m], periods_per_year)}
    idx = np.arange(len(strat))
    put("screen", idx < split_index); put("holdout", idx >= split_index); put("full", idx >= 0)
    label = None
    if bear_mask is not None:
        bm = np.asarray(bear_mask, bool)
        put("bear", bm); put("non_bear", ~bm)
        replace_ok = (seg["full"]["sharpe"] >= seg["full"]["spy_sharpe"] + 0.2
                      and seg["bear"]["sharpe"] >= seg["bear"]["spy_sharpe"])
        label = "可替代 SPY" if replace_ok else "只当组合零件"
    return {"gate_version": "2026-12-08", "tier": tier, "reason": reason, "label": label,
            "full": full, "holdout": ho, "segments": seg, "rf_periods_filled": int(rf_filled),
            "sharpe_convention": "rf=0", "self_financing": bool(self_financing)}
