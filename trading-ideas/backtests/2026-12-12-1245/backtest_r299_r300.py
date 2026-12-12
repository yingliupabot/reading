"""2026-12-12（claude，1245 PT）第二批：r299 短期动量（Medhat & Schmeling 2022）、r300 价格延迟（Hou & Moskowitz 2005），
及预注册救援 r299b / r300b（只做多）。规则见 PRE_REGISTER_r299.md / PRE_REGISTER_r300.md。
用法：python3 backtest_r299_r300.py r299 [r299b r300 r300b]。"""
import sys
import numpy as np, pandas as pd
import lib, xs_engine as xe, common_run as cr

NAMES = {"r299": "r299-sp500-short-term-momentum", "r299b": "r299b-sp500-short-term-momentum-long",
         "r300": "r300-sp500-price-delay", "r300b": "r300b-sp500-price-delay-long"}

C, mem = xe.load_panel()
idx = C.index
Cv = C.values
Rv = C.pct_change(fill_method=None).values
col = {t: i for i, t in enumerate(C.columns)}
_V = None


def volume_panel():
    global _V
    if _V is None:
        p = pd.read_parquet(lib.PRICES, columns=["date", "ticker", "volume"])
        p = p[(p.date >= xe.LOAD_FROM) & (p.date <= "2026-12-10")]
        _V = p.pivot(index="date", columns="ticker", values="volume").reindex(index=idx, columns=C.columns).values
    return _V


def pick_r299(d):
    V = volume_panel()
    F = d - 1
    m = xe.members_at(mem, idx[F], C.columns)
    ci = np.array([col[t] for t in m])
    px = Cv[F - 273:F + 1][:, ci]; vv = V[F - 272:F + 1][:, ci]
    ok = ~np.isnan(px).any(axis=0) & ~np.isnan(vv).any(axis=0) & (np.nan_to_num(vv[:-21]).mean(axis=0) > 0)
    ci = ci[ok]; names = [t for t, o in zip(m, ok) if o]
    R = Cv[F, ci] / Cv[F - 21, ci] - 1
    vol_recent = V[F - 20:F + 1][:, ci].sum(axis=0)
    vol_base = V[F - 272:F - 20][:, ci].mean(axis=0) * 21
    AV = vol_recent / vol_base
    qa = pd.qcut(pd.Series(AV).rank(method="first"), 5, labels=False).values
    qr = pd.qcut(pd.Series(R).rank(method="first"), 5, labels=False).values
    L = [names[i] for i in range(len(names)) if qa[i] == 4 and qr[i] == 4]
    S = [names[i] for i in range(len(names)) if qa[i] == 4 and qr[i] == 0]
    if len(L) < 5 or len(S) < 5:
        return None, None
    return L, S


WEEK_END = np.asarray(lib.week_end_mask(idx))


def weekly_positions(F):
    """F 及以前（只用已收完的周末）最后 57 个周末位置（52 周回归 + 4 期滞后 + 1）。"""
    return np.where(WEEK_END[: F + 1])[0][-57:]


def pick_r300(d):
    F = d - 1
    m = xe.members_at(mem, idx[F], C.columns)
    ci = np.array([col[t] for t in m])
    wp = weekly_positions(F)
    P = Cv[wp][:, ci]
    ok = ~np.isnan(P).any(axis=0)
    ci = ci[ok]; names = [t for t, o in zip(m, ok) if o]
    wr = Cv[wp][:, ci][1:] / Cv[wp][:, ci][:-1] - 1          # 56 周
    mk = Cv[wp, col["SPY"]][1:] / Cv[wp, col["SPY"]][:-1] - 1
    y = wr[4:]                                               # 52 周
    X0 = np.column_stack([np.ones(52), mk[4:]])
    X1 = np.column_stack([np.ones(52), mk[4:], mk[3:-1], mk[2:-2], mk[1:-3], mk[0:-4]])

    def r2(X):
        b, *_ = np.linalg.lstsq(X, y, rcond=None)
        res = y - X @ b
        tss = ((y - y.mean(axis=0)) ** 2).sum(axis=0)
        return 1 - (res ** 2).sum(axis=0) / tss

    r0, r1 = r2(X0), r2(X1)
    D1 = 1 - r0 / r1
    k = int(0.1 * len(names))
    order = np.argsort(D1)
    return [names[i] for i in order[-k:]], [names[i] for i in order[:k]]


def reb_r300():
    me = xe.period_end_positions(idx, "M")
    june = me[(idx[me].month == 6) & (idx[me] >= pd.Timestamp("2006-06-01")) & (idx[me] <= pd.Timestamp(cr.END))]
    last = me[idx[me] >= pd.Timestamp(cr.END)][0]
    return np.append(june, last)


if __name__ == "__main__":
    for VAR in sys.argv[1:] or ["r299", "r300"]:
        lo = VAR.endswith("b")
        if VAR.startswith("r299"):
            P = xe.run_portfolio(C, cr.rebalance_positions(idx), pick_r299, long_only=lo)
            note = "高异常成交量（近 21 日成交量 / 前 252 日日均×21）五分位 × 21 日收益五分位独立双重排序；做多高量赢家" + ("" if lo else "、做空高量输家")
        else:
            P = xe.run_portfolio(C, reb_r300(), pick_r300, long_only=lo)
            note = "每年 6 月末用过去 52 周周收益算 Hou-Moskowitz D1；做多延迟最高十分位" + ("" if lo else "、做空最低十分位") + "，持有一年"
        out = cr.finish(C, P, NAMES[VAR], VAR, lo, "等权；退市/价格中断后收益记 0；F = 调仓日前一天；" + note)
        f, h = out["full"], out["holdout"]
        print("%-6s tier=%s t=%.2f alpha=%.2f%% | holdout a=%.2f%% t=%.2f sh=%.2f | entries=%s leg=%.1f | cost=%s" % (
            VAR, out["tier"], f["t_gate"], 100 * f["alpha_annual"], 100 * h["alpha_annual"], h["t_gate"],
            out["segments"]["holdout"]["sharpe"], out["stock_entries"], out["avg_leg_size"], out["cost_sensitivity"]["cost_verdict"]))
