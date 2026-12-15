"""2026-12-15（claude，0445 PT）第三批：r508 跨资产 ETF 动量 + 相关性区制空头对冲（QuantConnect 研究帖 21050），
预注册救援 r508b（相关窗口 10/150）。规则见 PRE_REGISTER_r508.md。用法：python3 backtest_r508.py r508 [r508b]。"""
import sys
import numpy as np, pandas as pd
import lib, etf_engine as E

NAMES = {"r508": "r508-cross-asset-momentum-corr-short-hedge", "r508b": "r508b-cross-asset-momentum-corr-hedge-10-150"}
U = ["SPY", "IWM", "EFA", "EEM", "IYR", "QQQ", "LQD", "IEF", "TIP", "GLD"]


def avg_pair_corr(R, win):
    out = pd.Series(np.nan, index=R.index)
    n = R.shape[1]
    iu = np.triu_indices(n, 1)
    X = R.values
    for i in range(win - 1, len(R)):
        c = np.corrcoef(X[i - win + 1:i + 1].T)
        out.iloc[i] = np.nanmean(c[iu])
    return out


def run(VAR):
    short_w, long_w = (10, 150) if VAR.endswith("b") else (20, 250)
    E.START = "2007-08-01"
    C = E.load(U)
    C = C.loc[C[U].notna().all(axis=1)]
    rf_d, _ = lib.rf_daily_series(C.index)
    R = C[U].pct_change(fill_method=None).dropna()
    c = avg_pair_corr(R, short_w).reindex(C.index)
    c_long = c.rolling(long_w).mean()
    allme = E.month_ends(C.index)
    me = E.rebalance_dates(C.index)
    Cm = C.loc[allme, U]
    rows, flags = {}, []
    for d in me:
        i = Cm.index.get_loc(d)
        sc = sum(Cm.iloc[i] / Cm.iloc[i - k] - 1 for k in (3, 6, 9, 12)) / 4
        sc = sc.sort_values(ascending=False)
        w = pd.Series(0.0, index=U)
        w[sc.index[:4]] = 0.25
        on = bool(c.loc[d] > c_long.loc[d])
        flags.append(on)
        if on:
            w[sc.index[-1]] = -0.30
        rows[d] = w
    out = {}
    for d, row in rows.items():
        k = C.index.get_loc(d)
        out[C.index[k + 1]] = row
    T = pd.DataFrame(out).T.sort_index().reindex(columns=C.columns).fillna(0.0)
    P = E.simulate(T, C, rf_d, long_short=True)
    note = ("10 只跨资产 ETF（原文 13 只去掉面板没有的 USO/DBC/FXE）3/6/9/12 月平均收益排序，多前 4 各 25%%；"
            "%d 日平均两两相关 > 其 %d 日均值时空最后 1 名 30%%；空头所得不计息、借券 GC 0.5%%/年；策略侧扣 RF" % (short_w, long_w))
    return E.finish(P, C[["SPY"]], NAMES[VAR], VAR, False, note,
                    prefix="多头满仓占用本金、策略侧扣 RF（非 self-financing），择时空头腿借券费 GC 0.5%/年逐日计提、空头所得不计息", extra={"share_months_short_on": float(np.mean(flags)), "corr_windows": [short_w, long_w]}, freq="M")


if __name__ == "__main__":
    for a in sys.argv[1:] or ["r508"]:
        run(a)
