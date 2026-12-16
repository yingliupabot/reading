"""2026-12-16（claude，0445 PT）第一批：r619 个股时序动量（Lim, Wang & Yao 2018，JFE）S&P 500 时点成分版，及预注册救援 r619b（不做波动率缩放）。
规则见 PRE_REGISTER_r619.md。用法：python3 backtest_r619.py r619 [r619b]
收益口径：Σ w_i × (r_i − RF)（超额，self_financing），成本 5bps × 换手，空头名义 GC 0.5%/年借券费。"""
import os, sys
import numpy as np, pandas as pd
import lib, xs_engine as xe, etf_engine as E

NAMES = {"r619": "r619-sp500-stock-time-series-momentum", "r619b": "r619b-sp500-stock-tsmom-unscaled"}


def run(VAR):
    scaled = VAR == "r619"
    C, mem = xe.load_panel()
    idx = C.index
    rf_d, _ = lib.rf_daily_series(idx)
    R = C.pct_change(fill_method=None)
    # 事前波动：日收益平方 EWMA，质心 60 日（com=60），年化 ×261
    var = (R.fillna(0.0) ** 2).ewm(com=60, min_periods=60).mean()
    sig = np.sqrt(var * 261)
    pos = xe.period_end_positions(idx, "M")
    pos = pos[(idx[pos] >= pd.Timestamp("2006-10-01")) & (idx[pos] <= pd.Timestamp(E.END))]
    Rv = R.values
    rfv = rf_d.values
    cols = {t: i for i, t in enumerate(C.columns)}
    gross = np.zeros(len(idx)); turn = np.zeros(len(idx)); short_on = np.zeros(len(idx))
    prev = pd.Series(dtype=float)
    entries = 0; sizes = []; netexp = []; grossexp = []
    for k, d in enumerate(pos[:-1]):
        nxt = pos[k + 1]
        date = idx[d]
        names = xe.members_at(mem, date, C.columns)
        if d < 252:
            continue
        p0 = C.iloc[d - 252][names]; p1 = C.iloc[d][names]
        nmiss = C.iloc[d - 252:d + 1][names].isna().sum()
        ok = p0.notna() & p1.notna() & (nmiss <= 10) & sig.iloc[d][names].notna() & (sig.iloc[d][names] > 0)
        nm = list(ok[ok].index)
        r12 = (p1[nm] / p0[nm] - 1)
        s = np.sign(r12)
        w = s * (0.40 / sig.iloc[d][nm]) if scaled else s.astype(float)
        w = w / len(nm)
        sizes.append(len(nm)); netexp.append(float(w.sum())); grossexp.append(float(w.abs().sum()))
        # 换手
        tw = w.sub(prev, fill_value=0.0).abs().sum()
        turn[d] += float(tw)
        if date >= pd.Timestamp(E.START):
            old_sign = np.sign(prev.reindex(w.index).fillna(0.0))
            entries += int((np.sign(w) != old_sign).sum())
        ci = [cols[t] for t in nm]
        r = np.nan_to_num(Rv[d + 1:nxt + 1][:, ci], nan=0.0)
        g = np.cumprod(1 + r, axis=0)
        V = np.vstack([w.values, g * w.values])          # 每只仓位价值（相对本金 1）
        pnl = np.diff(V, axis=0).sum(axis=1)
        # 超额口径：减去持仓名义 × RF（多头融资；空头回款不计息 → 空头不加 RF）
        # 等价写法：Σ w (r − rf) 对多头；空头 −|w| r，回款不计息 → 空头侧不减不加 RF。
        long_v = np.clip(V[:-1], 0, None).sum(axis=1)
        gross[d + 1:nxt + 1] = pnl - long_v * rfv[d:nxt]
        short_on[d + 1:nxt + 1] = -np.clip(V[:-1], None, 0).sum(axis=1)
        prev = pd.Series(V[-1], index=nm)
    P = {"gross": pd.Series(gross, index=idx), "turn": pd.Series(turn, index=idx),
         "short_on": pd.Series(short_on, index=idx), "entries": entries, "sizes": sizes}
    out = finish(P, C, NAMES[VAR], VAR,
                 "每月末按过去 252 日收益符号定多空，%s；多头资金按 RF 计融资成本，空头回款不计息；"
                 "平均每期 %.0f 只、平均净敞口 %.2f、平均总敞口 %.2f" % (
                     "仓位 = 40%/事前波动（EWMA 质心 60 日）/ N" if scaled else "仓位 = 1/N（不做波动缩放）",
                     np.mean(sizes), np.mean(netexp), np.mean(grossexp)),
                 extra={"avg_gross_exposure": float(np.mean(grossexp)), "avg_net_exposure": float(np.mean(netexp)), "min_net_exposure": float(np.min(netexp)),
                        "max_net_exposure": float(np.max(netexp))})
    return out


def finish(P, C, NAME, VAR, impl, extra=None):
    spy_d = C["SPY"].pct_change(fill_method=None).fillna(0.0)
    closes = C[["SPY"]]
    B = lib.GC_BORROW_FLOOR

    def build(bps):
        return P["gross"] - bps / 1e4 * P["turn"] - P["short_on"] * B / 252

    def run_(bps, cs=None):
        return lib.evaluate(build(bps), spy_d, closes, E.START, E.END, "M", NAME, turnover=P["turn"],
                            n_trades=P["entries"], n_eff=450, cost_bps=bps, cost_sensitivity=cs,
                            borrow_fee_ann=B, has_short_leg=True, self_financing=True)

    cs = lib.run_cost_stress(lambda b: run_(b))
    out = run_(5, cs)
    g = lib.evaluate(build(0) + P["short_on"] * B / 252, spy_d, closes, E.START, E.END, "M", NAME + "_gross",
                     turnover=P["turn"], n_trades=P["entries"], n_eff=450, cost_bps=0, self_financing=True)
    os.remove(os.path.join(lib.HERE, "returns_%s_gross.csv" % NAME))
    net = build(5).loc[E.START:E.END]
    yr = (1 + net).groupby(lambda x: x.year).prod() - 1
    out.update({"variant": VAR, "stock_entries": P["entries"], "rebalances": len(P["sizes"]),
                "avg_names": float(np.mean(P["sizes"])),
                "gross_0bps": {"t_gate": g["full"]["t_gate"], "alpha_annual": g["full"]["alpha_annual"],
                               "holdout_alpha_annual": g["holdout"]["alpha_annual"], "holdout_t": g["holdout"]["t_gate"],
                               "sharpe": g["segments"]["full"]["sharpe"], "tier": g["tier"]},
                "yearly_net": {str(k): float(v) for k, v in yr.items()},
                "cash_convention": "多头名义按 RF 融资（扣 RF），空头回款不计息（rebate=0），策略收益即超额收益",
                "notes_impl": "个股时序动量多空（self_financing，超额口径），空头借券费 GC 0.5%/年逐日计提；" + impl})
    if extra:
        out.update(extra)
    lib.write(NAME, out)
    print("gross:", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in out["gross_0bps"].items()})
    print("yearly:", {k: round(v * 100, 1) for k, v in out["yearly_net"].items()})
    return out


if __name__ == "__main__":
    for v in (sys.argv[1:] or ["r619"]):
        run(v)
