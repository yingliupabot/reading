"""r183：S&P 500 个股 Betting Against Beta（Frazzini & Pedersen 2014 原构造：秩加权、beta 缩放、收缩 beta）；
r183b：两端十分位版（PRE_REGISTER_r183.md §14）。用法：python3 backtest_r183.py [r183|r183b]

实现：每期低 beta 腿持有 1/β_L 名义、高 beta 腿空 1/β_H 名义；现金差额 (1/β_H − 1/β_L) 按 RF 计息（为负即付息）。
日 pnl（相对本金 1）= (ΔL)/β_L − (ΔS)/β_H + (1/β_H − 1/β_L) × rf_d，L、S 是两腿从 1 起步的漂移净值。"""
import sys, os
import numpy as np, pandas as pd
import lib, xs_engine as xe

VAR = sys.argv[1] if len(sys.argv) > 1 else "r183"
NAME = {"r183": "r183-sp500-betting-against-beta", "r183b": "r183b-sp500-bab-decile-extremes"}[VAR]
START, END = "2006-12-01", "2026-11-30"
BORROW = lib.GC_BORROW_FLOOR

C, mem = xe.load_panel()
idx = C.index
L = np.log(C).diff().values
Rv = C.pct_change(fill_method=None).values
spy_col = list(C.columns).index("SPY")
col = {t: i for i, t in enumerate(C.columns)}
rf_d, _ = lib.rf_daily_series(idx)
rfv = rf_d.values
allp = xe.period_end_positions(idx, "M")
p_start = allp[idx[allp] < pd.Timestamp(START)][-1]
p_end = allp[idx[allp] >= pd.Timestamp(END)][0]
reb = allp[(allp >= p_start) & (allp <= p_end)]


def betas(d):
    F = d - 1
    m = xe.members_at(mem, idx[F], C.columns)
    ci = np.array([col[t] for t in m])
    w5 = L[F - 1259:F + 1][:, ci]; s5 = L[F - 1259:F + 1, spy_col]
    w1 = w5[-252:]; s1 = s5[-252:]
    ok = ((~np.isnan(w5)).sum(axis=0) >= 750) & ((~np.isnan(w1)).sum(axis=0) >= 120)
    out = {}
    sig_m = np.nanstd(s1, ddof=1)
    # 3 日重叠对数收益
    def ov3(a):
        return a[2:] + a[1:-1] + a[:-2]
    s3 = ov3(s5)
    for j in np.where(ok)[0]:
        x = w5[:, j]
        sig_i = np.nanstd(w1[:, j], ddof=1)
        x3 = ov3(x)
        msk = ~np.isnan(x3) & ~np.isnan(s3)
        if msk.sum() < 700:
            continue
        rho = np.corrcoef(x3[msk], s3[msk])[0, 1]
        out[m[j]] = 0.6 * rho * sig_i / sig_m + 0.4
    return pd.Series(out)


gross = np.zeros(len(idx)); turn = np.zeros(len(idx)); short_on = np.zeros(len(idx))
prev = {"L": None, "S": None}
entries, sizes, legbetas = 0, [], []
for k, d in enumerate(reb[:-1]):
    nd = reb[k + 1]
    b = betas(d)
    if VAR == "r183":
        z = b.rank()
        zc = z - z.mean()
        wH = zc.clip(lower=0); wH /= wH.sum()
        wL = (-zc).clip(lower=0); wL /= wL.sum()
    else:
        kk = int(0.1 * len(b)); srt = b.sort_values()
        wL = pd.Series(1.0 / kk, index=srt.index[:kk]); wH = pd.Series(1.0 / kk, index=srt.index[-kk:])
    bL = float((wL * b[wL.index]).sum()); bH = float((wH * b[wH.index]).sum())
    scale = {"L": 1.0 / bL, "S": 1.0 / bH}
    V = {}
    for leg, wt in (("L", wL[wL > 0]), ("S", wH[wH > 0])):
        ci = [col[t] for t in wt.index]
        r = np.nan_to_num(Rv[d + 1:nd + 1][:, ci], nan=0.0)
        g = np.cumprod(1 + r, axis=0)
        val = g @ wt.values
        V[leg] = np.concatenate([[1.0], val])
        new_notional = wt * scale[leg]
        old = prev[leg]
        turn[d] += float(new_notional.sub(old, fill_value=0.0).abs().sum()) if old is not None else float(new_notional.sum())
        entries += len(set(wt.index) - (set(old.index) if old is not None else set()))
        endw = g[-1] * wt.values
        prev[leg] = pd.Series(endw / endw.sum() * scale[leg], index=wt.index)
    sl = slice(d + 1, nd + 1)
    cash = scale["S"] - scale["L"]
    gross[sl] = np.diff(V["L"]) * scale["L"] - np.diff(V["S"]) * scale["S"] + cash * rfv[d:nd]
    short_on[sl] = V["S"][:-1] * scale["S"]
    sizes.append((int((wL > 0).sum()), int((wH > 0).sum()))); legbetas.append((bL, bH))

gross = pd.Series(gross, index=idx); turn = pd.Series(turn, index=idx); short_on = pd.Series(short_on, index=idx)
spy_d = C["SPY"].pct_change(fill_method=None).fillna(0.0)
closes = C[["SPY"]]


def build(cost_bps):
    return gross - cost_bps / 1e4 * turn - short_on * BORROW / 252


def run(cost_bps, cs=None):
    return lib.evaluate(build(cost_bps), spy_d, closes, START, END, "M", NAME, turnover=turn, n_trades=entries,
                        n_eff=450, cost_bps=cost_bps, cost_sensitivity=cs, borrow_fee_ann=BORROW,
                        has_short_leg=True, self_financing=True)


cs = lib.run_cost_stress(lambda b: run(b))
out = run(5, cs)
g = lib.evaluate(build(0) + short_on * BORROW / 252, spy_d, closes, START, END, "M", NAME + "_gross", turnover=turn,
                 n_trades=entries, n_eff=450, cost_bps=0, self_financing=True)
os.remove(os.path.join(lib.HERE, "returns_%s_gross.csv" % NAME))
net = build(5).loc[START:END]
yr = (1 + net).groupby(lambda x: x.year).prod() - 1
lb = np.array(legbetas)
out.update({"variant": VAR, "rebalances": len(sizes), "avg_leg_sizes": [float(np.mean([s[0] for s in sizes])),
                                                                         float(np.mean([s[1] for s in sizes]))],
            "avg_leg_beta": {"low": float(lb[:, 0].mean()), "high": float(lb[:, 1].mean())},
            "stock_entries": entries,
            "gross_0bps": {"t_gate": g["full"]["t_gate"], "alpha_annual": g["full"]["alpha_annual"],
                           "holdout_alpha_annual": g["holdout"]["alpha_annual"], "holdout_t": g["holdout"]["t_gate"],
                           "sharpe": g["segments"]["full"]["sharpe"], "tier": g["tier"]},
            "yearly_net": {str(k): float(v) for k, v in yr.items()},
            "notes_impl": "零成本 beta 中性（低 beta 腿 1/β_L 倍多、高 beta 腿 1/β_H 倍空，现金差额按 RF）；"
                          "收缩 beta = 0.6×ρ(5 年 3 日重叠)×σ_i/σ_m(1 年) + 0.4；退市/价格中断后收益记 0；"
                          "借券费 GC 0.5%/年 × 空头名义；成本按名义换手（含杠杆）"})
lib.write(NAME, out)
print("gross:", out["gross_0bps"]); print("leg betas:", out["avg_leg_beta"], out["avg_leg_sizes"])
print("yearly net:", {k: round(v * 100, 1) for k, v in out["yearly_net"].items()})
