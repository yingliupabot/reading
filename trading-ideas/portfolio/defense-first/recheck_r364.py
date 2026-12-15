"""r364 Defense First 独立复核。不 import common_bt / monthly_panel / gate / factors，
只用标准库 + numpy；从月线原始缓存和 Ken French 月度文件自己重建策略、自己写回归。
用法：python recheck_r364.py <数据目录>   数据目录里要有 ym_<TICKER>.csv（月末复权价）、
ff5_monthly.csv（Ken French FF5 月度原文件）、panel_SPY.csv（SPY 日线复权价，算熊市月用）。
默认 _work/backtests-2026-12-14/_work
"""
import csv, json, math, os, sys
import numpy as np
D = sys.argv[1] if len(sys.argv) > 1 else "_work/backtests-2026-12-14/_work"
HERE = os.path.dirname(os.path.abspath(__file__))

def ym(t):                                   # {'2008-05': price}
    out = {}
    for i, row in enumerate(csv.reader(open(os.path.join(D, "ym_%s.csv" % t)))):
        if i and row[1] != "": out[row[0]] = float(row[1])
    return out
def nxt(m, k=1):                             # 月份加减
    y, mo = int(m[:4]), int(m[5:]); n = y * 12 + (mo - 1) + k
    return "%04d-%02d" % (n // 12, n % 12 + 1)

DEF = ["TLT", "GLD", "DBC", "UUP"]; ALL = DEF + ["BIL", "SPY"]
px = {t: ym(t) for t in ALL}
def mom(t, m):                               # 1/3/6/12 个月收益的简单平均
    v = []
    for k in (1, 3, 6, 12):
        a, b = px[t].get(m), px[t].get(nxt(m, -k))
        if a is None or b is None: return None
        v.append(a / b - 1)
    return sum(v) / 4.0
def ret(t, m): return px[t][m] / px[t][nxt(m, -1)] - 1

last = max(px["SPY"]); m = "2005-12"; rows = []; prev = None
while nxt(m) <= last:
    sig = {t: mom(t, m) for t in DEF + ["BIL"]}
    if all(v is not None for v in sig.values()):
        order = sorted(DEF, key=lambda t: -sig[t])
        w = {t: 0.0 for t in DEF + ["SPY"]}
        for t, slot in zip(order, (0.4, 0.3, 0.2, 0.1)):
            w["SPY" if sig[t] < sig["BIL"] else t] += slot
        hold = nxt(m)
        g = sum(w[t] * ret(t, hold) for t in w if w[t] > 0)
        trn = sum(abs(w[t] - (prev[t] if prev else 0.0)) for t in w)
        rows.append((hold, g - trn * 5 / 1e4, ret("SPY", hold), trn)); prev = w
    m = nxt(m)
months = [r[0] for r in rows]
s = np.array([r[1] for r in rows]); b = np.array([r[2] for r in rows])

# 国库券利率：Ken French 月度文件 RF 列（%），缺的月份沿用最后一个值
rfmap = {}
for row in csv.reader(open(os.path.join(D, "ff5_monthly.csv"))):
    if row and len(row[0].strip()) == 6 and row[0].strip().isdigit():
        rfmap[row[0].strip()[:4] + "-" + row[0].strip()[4:]] = float(row[-1]) / 100.0
lastrf = max(rfmap); rf = np.array([rfmap.get(mm, rfmap[lastrf]) for mm in months])
filled = sum(1 for mm in months if mm not in rfmap)

def capm(y, x):                              # 一元回归的闭式解 + 手写 Bartlett HAC
    n = len(y); xb, yb = x.mean(), y.mean()
    sxx = ((x - xb) ** 2).sum(); beta = ((x - xb) * (y - yb)).sum() / sxx; alpha = yb - beta * xb
    e = y - alpha - beta * x
    se_ols = math.sqrt((e ** 2).sum() / (n - 2) * (1.0 / n + xb ** 2 / sxx))
    L = int(math.floor(4 * (n / 100.0) ** (2.0 / 9.0)))
    # alpha 的影响函数：h_t = e_t * (1/n - xb (x_t - xb)/sxx)；HAC 方差 = Σ 核加权自协方差
    h = e * (1.0 / n - xb * (x - xb) / sxx)
    v = (h * h).sum()
    for l in range(1, L + 1):
        v += 2 * (1 - l / (L + 1.0)) * (h[l:] * h[:-l]).sum()
    return alpha, beta, alpha / se_ols, alpha / math.sqrt(v), float(np.corrcoef(y, x)[0, 1]), L
sh = lambda r: r.mean() / r.std(ddof=1) * math.sqrt(12)
def mdd(r):
    eq, pk, worst = 1.0, None, 0.0
    for v in r:
        eq *= 1 + v; pk = eq if pk is None else max(pk, eq); worst = min(worst, eq / pk - 1)
    return worst
n = len(s); k = int(n * 0.7)
a, be, to, tn, co, L = capm(s - rf, b - rf)
ah, bh, toh, tnh, coh, Lh = capm(s[k:] - rf[k:], b[k:] - rf[k:])
mine = {"n": n, "first": months[0], "last": months[-1], "split_month": months[k], "rf_filled": filled,
        "alpha_annual": a * 12, "beta": be, "corr": co, "t_ols": to, "t_nw": tn, "nw_lag": L,
        "holdout_alpha_annual": ah * 12, "holdout_t_ols": toh, "holdout_t_nw": tnh,
        "sharpe_full": sh(s), "sharpe_spy": sh(b), "sharpe_screen": sh(s[:k]), "sharpe_holdout": sh(s[k:]),
        "spy_sharpe_screen": sh(b[:k]), "spy_sharpe_holdout": sh(b[k:]),
        "mdd": mdd(s), "mdd_spy": mdd(b), "cum": float(np.prod(1 + s) - 1), "cum_spy": float(np.prod(1 + b) - 1),
        "turnover_per_year": sum(r[3] for r in rows) / (n / 12.0)}
# 熊市月：SPY 日线复权价按月末取值，自 2005 起的历史高点回撤 <= -20%
me = {}
for i, row in enumerate(csv.reader(open(os.path.join(D, "panel_SPY.csv")))):
    if i and row[1] != "": me[row[0][:7]] = float(row[1])
pk = 0.0; bear = {}
for mm in sorted(me):
    pk = max(pk, me[mm]); bear[mm] = me[mm] / pk - 1 <= -0.20
bm = np.array([bear.get(mm, False) for mm in months])
mine.update({"bear_n": int(bm.sum()), "sharpe_bear": sh(s[bm]), "spy_sharpe_bear": sh(b[bm]),
             "sharpe_nonbear": sh(s[~bm]), "spy_sharpe_nonbear": sh(b[~bm])})

res_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(D, "..", "results_r364.json")
R = json.load(open(res_path)); F, H, S = R["full"], R["holdout"], R["segments"]
ref = {"n": F["n"], "alpha_annual": F["alpha_annual"], "beta": F["beta"], "corr": F["corr"], "t_ols": F["t_ols"],
       "t_nw": F["t_nw"], "nw_lag": F["nw_lag"], "holdout_alpha_annual": H["alpha_annual"],
       "holdout_t_ols": H["t_ols"], "holdout_t_nw": H["t_nw"], "sharpe_full": S["full"]["sharpe"],
       "sharpe_spy": S["full"]["spy_sharpe"], "sharpe_screen": S["screen"]["sharpe"],
       "sharpe_holdout": S["holdout"]["sharpe"], "spy_sharpe_screen": S["screen"]["spy_sharpe"],
       "spy_sharpe_holdout": S["holdout"]["spy_sharpe"], "mdd": R["max_drawdown"]["strategy"],
       "mdd_spy": R["max_drawdown"]["spy"], "cum": R["cumulative"]["strategy_total"],
       "cum_spy": R["cumulative"]["spy_total"], "turnover_per_year": R["turnover_per_year"],
       "rf_filled": R["rf_periods_filled"], "bear_n": S["bear"]["n"], "sharpe_bear": S["bear"]["sharpe"],
       "spy_sharpe_bear": S["bear"]["spy_sharpe"], "sharpe_nonbear": S["non_bear"]["sharpe"],
       "spy_sharpe_nonbear": S["non_bear"]["spy_sharpe"]}
out = {"recheck": mine, "compare": {}}; worst = 0.0
for kk, v in ref.items():
    d = abs(mine[kk] - v); worst = max(worst, d)
    out["compare"][kk] = {"recheck": mine[kk], "main": v, "abs_diff": d}
    print("%-22s %14.8f %14.8f  diff %.2e" % (kk, mine[kk], v, d))
out["max_abs_diff"] = worst; out["all_match_1e-8"] = bool(worst < 1e-8)
print("split month", months[k], "| max abs diff %.2e" % worst, "| MATCH" if worst < 1e-8 else "| MISMATCH")
json.dump(out, open(os.path.join(HERE, "recheck_r364.json"), "w"), indent=1, ensure_ascii=False)
