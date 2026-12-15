"""r364 Defense First：研读页用的补充分析（本页另算）。
输入：monthly_r364.csv（series_r364.py 导出，已与 results_r364.json 对账）；
敏感性一节另需月线缓存目录（ym_<TICKER>.csv）。输出 analysis_r364.json。
除「分段累计/年化/回撤」是把主回测序列换个切法外，其余都是探索性分析：
未预注册、不进合规门、不改判定、不据此选版本。
用法：python analysis_r364.py <月线缓存目录>   默认 _work/backtests-2026-12-14/_work
"""
import json, math, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 else "_work/backtests-2026-12-14/_work"
d = pd.read_csv(os.path.join(HERE, "monthly_r364.csv"))
s, b, rf = d.strat_net_5bps.values, d.spy.values, d.rf.values
n = len(d); k = int(n * 0.7); bear = d.bear.values.astype(bool)
DEF = ["TLT", "GLD", "DBC", "UUP"]; HOLD = DEF + ["SPY"]

def sh(r): return float(r.mean() / r.std(ddof=1) * math.sqrt(12)) if len(r) > 2 and r.std(ddof=1) > 0 else None
def cum(r): return float(np.prod(1 + r) - 1)
def ann(r): return float((1 + cum(r)) ** (12.0 / len(r)) - 1)
def mdd(r):
    w = np.cumprod(1 + r); return float((w / np.maximum.accumulate(w) - 1).min())
def mdd0(r):                                   # 起点净值 1.0 也算峰值（主回测 gate.max_drawdown 从第一期期末起算）
    w = np.concatenate([[1.0], np.cumprod(1 + r)]); return float((w / np.maximum.accumulate(w) - 1).min())
def vol(r): return float(r.std(ddof=1) * math.sqrt(12))
def capm(y, x):
    X = np.column_stack([np.ones(len(y)), x]); XtXi = np.linalg.inv(X.T @ X); bb = XtXi @ X.T @ y
    e = y - X @ bb; se = math.sqrt(e @ e / (len(y) - 2) * XtXi[0, 0])
    L = int(math.floor(4 * (len(y) / 100.0) ** (2 / 9.0))); Xe = X * e[:, None]; S = Xe.T @ Xe
    for l in range(1, L + 1):
        G = Xe[l:].T @ Xe[:-l]; S += (1 - l / (L + 1.0)) * (G + G.T)
    V = XtXi @ S @ XtXi
    return {"alpha_annual": float(bb[0] * 12), "beta": float(bb[1]), "t_ols": float(bb[0] / se),
            "t_nw": float(bb[0] / math.sqrt(V[0, 0])), "t_gate": float(min(bb[0] / se, bb[0] / math.sqrt(V[0, 0])))}
def stats(r, base=None, rfx=None):
    o = {"n": int(len(r)), "cum": cum(r), "ann": ann(r), "vol_ann": vol(r), "sharpe": sh(r), "mdd": mdd(r)}
    if base is not None: o.update(capm(r - rfx, base - rfx)); o["corr"] = float(np.corrcoef(r, base)[0, 1])
    return o
A = {"note": "本页另算；探索性部分未预注册、不改判定", "window": [d.month.iloc[0], d.month.iloc[-1]], "n": n}

# 1 分段：累计、年化、回撤（主回测序列换个切法）
seg = {"full": slice(0, n), "screen": slice(0, k), "holdout": slice(k, n)}
A["segments"] = {nm: {"months": [d.month.values[sl][0], d.month.values[sl][-1]],
                      "strat": stats(s[sl]), "spy": stats(b[sl])} for nm, sl in seg.items()}
for nm, m in (("bear", bear), ("non_bear", ~bear)):
    A["segments"][nm] = {"strat": {"n": int(m.sum()), "cum": cum(s[m]), "sharpe": sh(s[m]), "mdd": mdd(s[m])},
                         "spy": {"n": int(m.sum()), "cum": cum(b[m]), "sharpe": sh(b[m]), "mdd": mdd(b[m])}}
A["bear_months"] = d.month[bear].tolist()
A["monthly"] = {"mean": float(s.mean()), "neg_months": int((s < 0).sum()), "best": float(s.max()), "worst": float(s.min()),
                "best_month": d.month[int(s.argmax())], "worst_month": d.month[int(s.argmin())],
                "spy_worst": float(b.min()), "spy_worst_month": d.month[int(b.argmin())],
                "vol_ann": vol(s), "spy_vol_ann": vol(b)}
w = np.cumprod(1 + s); dd = w / np.maximum.accumulate(w) - 1; i = int(dd.argmin())
A["mdd_dates"] = {"peak": d.month[int(w[:i + 1].argmax())], "trough": d.month[i]}
wb = np.cumprod(1 + b); ddb = wb / np.maximum.accumulate(wb) - 1; j = int(ddb.argmin())
A["mdd_dates_spy"] = {"peak": d.month[int(wb[:j + 1].argmax())], "trough": d.month[j]}
A["mdd_from_start"] = {"strat": mdd0(s), "spy": mdd0(b), "note": "把起点净值 1.0 也算峰值的口径；主回测口径从第一期期末起算"}

# 2 逐年
yr = d.month.str[:4]
A["yearly"] = [{"year": y, "n": int((yr == y).sum()), "strat": cum(s[(yr == y).values]), "spy": cum(b[(yr == y).values])}
               for y in sorted(yr.unique())]
A["yearly_summary"] = {"years_beat_spy": int(sum(1 for r in A["yearly"] if r["strat"] > r["spy"])),
                       "years_negative": int(sum(1 for r in A["yearly"] if r["strat"] < 0)),
                       "spy_years_negative": int(sum(1 for r in A["yearly"] if r["spy"] < 0)), "years": len(A["yearly"])}

# 3 持仓
W = d[["w_" + c for c in HOLD]].values
A["holdings"] = {c: {"avg_weight": float(W[:, i].mean()), "pct_months_held": float((W[:, i] > 0).mean()),
                     "months_held": int((W[:, i] > 0).sum()), "pct_months_top_slot": float((W[:, i] >= 0.4 - 1e-9).mean())}
                 for i, c in enumerate(HOLD)}
spyw = d.w_SPY.round(1)
A["spy_weight_dist"] = {("%.0f%%" % (v * 100)): int((spyw == v).sum()) for v in sorted(spyw.unique())}
# 各资产对组合毛收益的贡献（权重×当月收益，逐月相加，算术和，不是复利）
contrib = {c: float((d["w_" + c] * d["ret_" + c]).sum()) for c in HOLD}
A["contribution_sum_arith"] = contrib
A["contribution_per_year"] = {c: v / (n / 12.0) for c, v in contrib.items()}
A["cost_total_arith"] = float((d.strat_gross - d.strat_net_5bps).sum())

# 4 机制检查：SPY 仓位档 vs 当月（信号后一个月）SPY 收益
bk = []
for lab, lo, hi in (("0%", -1, 0.05), ("10%–30%", 0.05, 0.35), ("40%–60%", 0.35, 0.65), ("70%–100%", 0.65, 1.01)):
    m = ((d.w_SPY > lo) & (d.w_SPY <= hi)).values
    if m.sum():
        bk.append({"bucket": lab, "n": int(m.sum()), "spy_mean_month": float(b[m].mean()), "spy_ann_arith": float(b[m].mean() * 12),
                   "spy_pct_pos": float((b[m] > 0).mean()), "strat_mean_month": float(s[m].mean())})
A["spy_weight_buckets"] = bk

# 5 压力时段放大
EP = {"2008-06→2009-03 金融危机（窗口从 2008-06 才开始）": ("2008-06", "2009-03"),
      "2020-01→2020-04 新冠急跌": ("2020-01", "2020-04"),
      "2022-01→2022-12 股债双杀": ("2022-01", "2022-12")}
A["episodes"] = {}
for nm, (a0, a1) in EP.items():
    m = ((d.month >= a0) & (d.month <= a1)).values
    A["episodes"][nm] = {"from": a0, "to": a1, "n": int(m.sum()), "strat_cum": cum(s[m]), "spy_cum": cum(b[m]),
                         "strat_mdd": mdd0(s[m]), "spy_mdd": mdd0(b[m]),
                         "avg_w": {c: float(d["w_" + c][m].mean()) for c in HOLD},
                         "asset_cum": {c: cum(d["ret_" + c][m].values) for c in HOLD + ["BIL"]}}
# 2022 逐月：权重与贡献
m22 = d[d.month.str[:4] == "2022"]
A["y2022"] = {"months": m22.month.tolist(), "strat": m22.strat_net_5bps.tolist(), "spy": m22.spy.tolist(),
              "weights": {c: m22["w_" + c].tolist() for c in HOLD},
              "contrib_sum": {c: float((m22["w_" + c] * m22["ret_" + c]).sum()) for c in HOLD},
              "asset_cum": {c: cum(m22["ret_" + c].values) for c in HOLD + ["BIL"]},
              "sixty_forty_spy_tlt": cum((0.6 * m22.ret_SPY + 0.4 * m22.ret_TLT).values)}

# 6 滚动 36 个月
ra, rs, rb = [], [], []
for t in range(36, n + 1):
    sl = slice(t - 36, t); c = capm(s[sl] - rf[sl], b[sl] - rf[sl])
    ra.append(c["alpha_annual"]); rs.append(sh(s[sl])); rb.append(sh(b[sl]))
A["rolling36"] = {"end_months": d.month[35:].tolist(), "alpha_annual": ra, "sharpe": rs, "spy_sharpe": rb,
                  "pct_alpha_pos": float(np.mean(np.array(ra) > 0)), "alpha_min": float(min(ra)), "alpha_max": float(max(ra)),
                  "alpha_min_month": d.month[35 + int(np.argmin(ra))], "pct_sharpe_ge_spy": float(np.mean(np.array(rs) >= np.array(rb)))}

# 7 成本敏感性（0/5/10/20/30/50bps 单边）
cs = {}
for bps in (0, 5, 10, 20, 30, 50):
    r = d.strat_gross.values - d.turnover_oneway.values * bps / 1e4
    c = capm(r - rf, b - rf); h = capm(r[k:] - rf[k:], b[k:] - rf[k:])
    cs[str(bps)] = {"t_gate": c["t_gate"], "alpha_annual": c["alpha_annual"], "holdout_t": h["t_gate"],
                    "holdout_alpha_annual": h["alpha_annual"], "ann": ann(r), "sharpe": sh(r)}
A["cost_sensitivity"] = cs

# 8 和 SPY 搭着拿（每月再平衡，探索性，权重未预注册）
A["blend"] = {}
for ws in (1.0, 0.75, 0.5, 0.25, 0.0):
    r = ws * s + (1 - ws) * b
    A["blend"]["%d/%d" % (round(ws * 100), round((1 - ws) * 100))] = {
        "full": {kk: stats(r)[kk] for kk in ("cum", "ann", "vol_ann", "sharpe", "mdd")},
        "holdout_sharpe": sh(r[k:]), "bear_sharpe": sh(r[bear])}

# 9 发表后样本外：SSRN 2025-07-10 挂出 → 2025-07 月末信号起，持有月 2025-08 起
m = (d.month >= "2025-08").values
A["post_publication"] = {"from": "2025-08", "to": d.month.iloc[-1], "strat": stats(s[m], b[m], rf[m]), "spy": stats(b[m]),
                         "months_beat_spy": int((s[m] > b[m]).sum())}
m = (d.month < "2025-08").values
A["pre_publication"] = {"strat": stats(s[m], b[m], rf[m]), "spy": stats(b[m])}

# 10 敏感性：去掉任一防守资产 / UUP 槽位改持 BIL（稳健性展示，不是调参，不据此选版本）
def ymf(t):
    x = pd.read_csv(os.path.join(D, "ym_%s.csv" % t), index_col=0)["adj"]; x.index = pd.PeriodIndex(x.index, freq="M"); return x
P = pd.DataFrame({t: ymf(t) for t in DEF + ["BIL", "SPY"]}); Rm = P.pct_change()
SC = sum((P / P.shift(q) - 1) for q in (1, 3, 6, 12)) / 4
months = pd.PeriodIndex(d.month, freq="M")
def variant(assets, slots, uup_to_bil=False, spy_filter=False):
    out = []; prev = None
    for hm in months:
        sg = SC.loc[hm - 1]; w = {c: 0.0 for c in DEF + ["SPY", "BIL"]}
        for c, sl in zip(sorted(assets, key=lambda c: -sg[c]), slots):
            tgt = "SPY" if sg[c] < sg["BIL"] else c
            if uup_to_bil and tgt == "UUP": tgt = "BIL"
            w[tgt] += sl
        tr = sum(abs(w[c] - (prev[c] if prev else 0)) for c in w)
        out.append(sum(w[c] * Rm.loc[hm, c] for c in w if w[c]) - tr * 5 / 1e4); prev = w
    return np.array(out)
base = variant(DEF, [0.4, 0.3, 0.2, 0.1])
assert np.allclose(base, s, atol=1e-12), "基准版重建与主回测序列不一致"
V = {"原版（四只）": base}
for drop in DEF:
    V["去掉 %s（三只，槽位 40/30/20 归一成 4/9、3/9、2/9）" % drop] = variant([c for c in DEF if c != drop], [4 / 9., 3 / 9., 2 / 9.])
V["UUP 槽位改持 BIL（Allocate Smartly 文中的建议）"] = variant(DEF, [0.4, 0.3, 0.2, 0.1], uup_to_bil=True)
V["四只等权 25% 槽位（不按排名加权）"] = variant(DEF, [0.25] * 4)
A["sensitivity"] = {nm: {**{kk: vv for kk, vv in stats(r, b, rf).items() if kk in ("cum", "ann", "sharpe", "mdd", "alpha_annual", "beta", "t_gate")},
                         "holdout_t": capm(r[k:] - rf[k:], b[k:] - rf[k:])["t_gate"], "holdout_sharpe": sh(r[k:]),
                         "bear_sharpe": sh(r[bear])} for nm, r in V.items()}

# 11 当前信号：最新完整月末
lastm = SC.dropna().index[-1]; sg = SC.loc[lastm]; cw = {c: 0.0 for c in HOLD}; rank = sorted(DEF, key=lambda c: -sg[c])
for c, sl in zip(rank, [0.4, 0.3, 0.2, 0.1]): cw["SPY" if sg[c] < sg["BIL"] else c] += sl
A["current_signal"] = {"signal_month_end": str(lastm), "hold_month": str(lastm + 1), "momentum": {c: float(sg[c]) for c in DEF + ["BIL", "SPY"]},
                       "rank": rank, "below_bil": [c for c in DEF if sg[c] < sg["BIL"]], "weights": cw,
                       "prev_weights": {c: float(d["w_" + c].iloc[-1]) for c in HOLD},
                       "components": {c: {str(q): float(P[c].loc[lastm] / P[c].loc[lastm - q] - 1) for q in (1, 3, 6, 12)} for c in DEF + ["BIL"]}}
json.dump(A, open(os.path.join(HERE, "analysis_r364.json"), "w"), indent=1, ensure_ascii=False)
print("wrote analysis_r364.json")
