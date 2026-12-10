"""r182：DRI 日收益信息（Cakici et al. 2026 思路的本库实现）：上月 21 个日收益（时间顺序 + 大小排序）
→ 弹性网逐年扩展窗口拟合 → 预测最高 10% 多 / 最低 10% 空；r182b：只做多（PRE_REGISTER_r182.md §14）。
用法：python3 backtest_r182.py [r182|r182b]"""
import sys, os
import numpy as np, pandas as pd
from scipy.stats import rankdata
from sklearn.linear_model import ElasticNet
import lib, xs_engine as xe

VAR = sys.argv[1] if len(sys.argv) > 1 else "r182"
NAME = {"r182": "r182-sp500-daily-return-information", "r182b": "r182b-sp500-daily-return-information-long"}[VAR]
LONG_ONLY = VAR == "r182b"
START, END = "2006-12-01", "2026-11-30"
TRAIN_FROM = "2001-01-01"
BORROW = lib.GC_BORROW_FLOOR

C, mem = xe.load_panel()
idx = C.index
Rv = C.pct_change(fill_method=None).values
col = {t: i for i, t in enumerate(C.columns)}
allp = xe.period_end_positions(idx, "M")
allp = allp[idx[allp] >= pd.Timestamp(TRAIN_FROM) - pd.Timedelta(days=40)]


def crank(a):
    """逐列截面秩变换到 [-0.5, 0.5]。"""
    n = a.shape[0]
    return (np.apply_along_axis(rankdata, 0, a) - 1) / (n - 1) - 0.5


months = {}   # d -> (names, X, y_raw or None)
for k, d in enumerate(allp):
    F = d - 1
    m = xe.members_at(mem, idx[F], C.columns)
    ci = np.array([col[t] for t in m])
    w = Rv[F - 20:F + 1][:, ci][::-1]          # 行 0 = F 当天（r_1）
    ok = ~np.isnan(w).any(axis=0)
    ci = ci[ok]; names = [t for t, o in zip(m, ok) if o]
    w = w[:, ok]
    chrono = w.T                                 # n × 21
    ranked = -np.sort(-w.T, axis=1)              # 从大到小
    X = crank(np.hstack([chrono, ranked]))
    y = None
    if k + 1 < len(allp):
        nd = allp[k + 1]
        rr = np.nan_to_num(Rv[d + 1:nd + 1][:, ci], nan=0.0)
        y = np.prod(1 + rr, axis=0) - 1
    months[d] = (names, X, y)

preds = {}
fit_log = []
model = None
for k, d in enumerate(allp):
    if idx[d] < pd.Timestamp(START) - pd.Timedelta(days=40):
        continue
    if model is None or idx[d].month == 11:
        tr = [dd for dd in allp[:k] if months[dd][2] is not None and idx[dd] >= pd.Timestamp(TRAIN_FROM)]
        Xs = np.vstack([months[dd][1] for dd in tr])
        ys = np.concatenate([crank(months[dd][2][:, None])[:, 0] for dd in tr])
        model = ElasticNet(alpha=1e-4, l1_ratio=0.5, fit_intercept=True, max_iter=5000).fit(Xs, ys)
        fit_log.append({"fit_date": str(idx[d].date()), "train_months": len(tr), "rows": int(len(ys)),
                        "coef_chrono_1_5": [round(float(c), 4) for c in model.coef_[:5]],
                        "coef_ranked_top3_bottom3": [round(float(c), 4) for c in
                                                     list(model.coef_[21:24]) + list(model.coef_[-3:])],
                        "nonzero": int((model.coef_ != 0).sum())})
    names, X, _ = months[d]
    preds[d] = (names, model.predict(X))


def pick(d):
    if d not in preds:
        return None, None
    names, p = preds[d]
    k = int(0.1 * len(names))
    order = np.argsort(p)
    return [names[i] for i in order[-k:]], [names[i] for i in order[:k]]


p_start = allp[idx[allp] < pd.Timestamp(START)][-1]
p_end = allp[idx[allp] >= pd.Timestamp(END)][0]
reb = allp[(allp >= p_start) & (allp <= p_end)]
P = xe.run_portfolio(C, reb, pick, long_only=LONG_ONLY)
spy_d = C["SPY"].pct_change(fill_method=None).fillna(0.0)
closes = C[["SPY"]]


def build(cost_bps):
    return P["gross"] - cost_bps / 1e4 * P["turn"] - P["short_on"] * BORROW / 252


def run(cost_bps, cs=None):
    kw = {} if LONG_ONLY else dict(borrow_fee_ann=BORROW, has_short_leg=True, self_financing=True)
    return lib.evaluate(build(cost_bps), spy_d, closes, START, END, "M", NAME, turnover=P["turn"],
                        n_trades=P["entries"], n_eff=450, cost_bps=cost_bps, cost_sensitivity=cs, **kw)


cs = lib.run_cost_stress(lambda b: run(b))
out = run(5, cs)
kw = {} if LONG_ONLY else dict(self_financing=True)
g = lib.evaluate(build(0) + P["short_on"] * BORROW / 252, spy_d, closes, START, END, "M", NAME + "_gross",
                 turnover=P["turn"], n_trades=P["entries"], n_eff=450, cost_bps=0, **kw)
os.remove(os.path.join(lib.HERE, "returns_%s_gross.csv" % NAME))
net = build(5).loc[START:END]
yr = (1 + net).groupby(lambda x: x.year).prod() - 1
out.update({"variant": VAR, "rebalances": len(P["sizes"]), "avg_leg_size": float(np.mean(P["sizes"])),
            "stock_entries": P["entries"], "model_fits": fit_log,
            "gross_0bps": {"t_gate": g["full"]["t_gate"], "alpha_annual": g["full"]["alpha_annual"],
                           "holdout_alpha_annual": g["holdout"]["alpha_annual"], "holdout_t": g["holdout"]["t_gate"],
                           "sharpe": g["segments"]["full"]["sharpe"], "tier": g["tier"]},
            "yearly_net": {str(k): float(v) for k, v in yr.items()},
            "notes_impl": ("只做多、全额投入（策略侧扣 RF）" if LONG_ONLY else
                           "零成本多空（self_financing），空头借券费 GC 0.5%/年逐日计提") +
                          "；等权；退市/价格中断后收益记 0；ElasticNet(alpha=1e-4, l1_ratio=0.5) 每年 11 月底扩展窗口重拟合，"
                          "训练从 2001-01 形成月起；特征与目标都做截面秩变换"})
lib.write(NAME, out)
print("gross:", out["gross_0bps"])
print("fits first/last:", fit_log[0], fit_log[-1])
print("yearly net:", {k: round(v * 100, 1) for k, v in out["yearly_net"].items()})
