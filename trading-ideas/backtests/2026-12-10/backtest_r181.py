"""r181：S&P 500 个股残差动量多空（Blitz, Huij & Martens 2011，CAPM 残差版）；
r181b：只做多分数最高 10%（PRE_REGISTER_r181.md §14 写死的救援）。用法：python3 backtest_r181.py [r181|r181b]"""
import sys, os
import numpy as np, pandas as pd
import lib, xs_engine as xe

VAR = sys.argv[1] if len(sys.argv) > 1 else "r181"
NAME = {"r181": "r181-sp500-residual-momentum", "r181b": "r181b-sp500-residual-momentum-long"}[VAR]
LONG_ONLY = VAR == "r181b"
START, END = "2006-12-01", "2026-11-30"
BORROW = lib.GC_BORROW_FLOOR

C, mem = xe.load_panel()
idx = C.index
Cv = C.values
spy_col = list(C.columns).index("SPY")
col = {t: i for i, t in enumerate(C.columns)}
allp = xe.period_end_positions(idx, "M")
p_start = allp[idx[allp] < pd.Timestamp(START)][-1]
p_end = allp[idx[allp] >= pd.Timestamp(END)][0]
reb = allp[(allp >= p_start) & (allp <= p_end)]
rf_d, _ = lib.rf_daily_series(idx)
rf_cum = np.cumprod(1 + rf_d.values)          # 用来算任意两日之间的 RF 复利


def pick(d):
    F = d - 1
    k_me = np.searchsorted(allp, d)          # d 在 allp 里的序号
    if k_me < 37:
        return None, None
    pts = np.concatenate([allp[k_me - 37:k_me], [F]])               # 37 个过去月末 + F，共 38 个点
    m = xe.members_at(mem, idx[F], C.columns)
    ci = np.array([col[t] for t in m])
    P = Cv[pts][:, ci]
    ok = ~np.isnan(P).any(axis=0)
    ci = ci[ok]; names = [t for t, o in zip(m, ok) if o]
    P = P[:, ok]
    r = P[1:] / P[:-1] - 1                   # 37 个月收益，取后 36 个
    r = r[-36:]
    spy = Cv[pts, spy_col]; rm = (spy[1:] / spy[:-1] - 1)[-36:]
    rf = (rf_cum[pts[1:]] / rf_cum[pts[:-1]] - 1)[-36:]
    y = r - rf[:, None]; x = rm - rf
    xm = x - x.mean()
    b = (xm[:, None] * (y - y.mean(axis=0))).sum(axis=0) / (xm ** 2).sum()
    a = y.mean(axis=0) - b * x.mean()
    e = y - a[None, :] - b[None, :] * x[:, None]
    ef = e[24:35]                            # 持有月 h 的 h−12…h−2（跳过最近一个月 e[35]）
    score = ef.sum(axis=0) / ef.std(axis=0, ddof=1)
    k = int(0.1 * len(names))
    if k < 5:
        return None, None
    order = np.argsort(score)
    return [names[i] for i in order[-k:]], [names[i] for i in order[:k]]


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
            "stock_entries": P["entries"],
            "gross_0bps": {"t_gate": g["full"]["t_gate"], "alpha_annual": g["full"]["alpha_annual"],
                           "holdout_alpha_annual": g["holdout"]["alpha_annual"], "holdout_t": g["holdout"]["t_gate"],
                           "sharpe": g["segments"]["full"]["sharpe"], "tier": g["tier"]},
            "yearly_net": {str(k): float(v) for k, v in yr.items()},
            "notes_impl": ("只做多、全额投入（策略侧扣 RF）" if LONG_ONLY else
                           "零成本多空（self_financing），空头借券费 GC 0.5%/年逐日计提") +
                          "；等权（无市值数据）；退市/价格中断后收益记 0；残差为 36 个月 CAPM（SPY）回归残差，"
                          "分数 = h−12…h−2 残差和 / 残差标准差；F = 调仓日前一天"})
lib.write(NAME, out)
print("gross:", out["gross_0bps"])
print("yearly net:", {k: round(v * 100, 1) for k, v in out["yearly_net"].items()})
