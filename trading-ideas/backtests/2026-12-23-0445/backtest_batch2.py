"""2026-12-23（claude，0445 PT）第二批：r879 不分红股动量只做多（QuantConnect Research 21160 / Cannon & Lynch 2025 思路）；
r879b 不分红股内部动量五分位多空。规则见 PRE_REGISTER_batch2.md。用法：python3 backtest_batch2.py r879 r879b"""
import sys
import numpy as np, pandas as pd
import lib, xs_engine as xe, run_common as rc

NAMES = {"r879": "r879-sp500-nonpayer-momentum-long", "r879b": "r879b-sp500-nonpayer-momentum-ls"}


def load_div(C):
    p = pd.read_parquet(lib.PRICES, columns=["date", "ticker", "dividends"])
    p = p[(p.date >= xe.LOAD_FROM) & (p.date <= "2026-12-10")]
    D = p.pivot(index="date", columns="ticker", values="dividends").reindex(index=C.index, columns=C.columns)
    return D.fillna(0.0).values


def run(VAR, C, mem):
    idx = C.index; Cv = C.values
    D = load_div(C)
    paid = pd.DataFrame((D > 0).astype(float)).rolling(252, min_periods=252).sum().values  # 过去 252 日分红次数
    cols = np.array(C.columns); colidx = {t: i for i, t in enumerate(cols)}
    reb = rc.rebalance_positions(idx, "M")
    me = xe.period_end_positions(idx, "M"); jmap = {p: j for j, p in enumerate(me)}
    stats = {"n_nonpayer": [], "n_pick": [], "spy_months": 0}

    def base(d):
        j = jmap[d]
        names = xe.members_at(mem, idx[d], C.columns)
        ci = np.array([colidx[t] for t in names])
        with np.errstate(all="ignore"):
            M = Cv[me[j - 1], ci] / Cv[me[j - 12], ci] - 1
        ok = np.isfinite(M) & np.isfinite(Cv[d, ci]) & np.isfinite(paid[d, ci])
        M = pd.Series(M[ok], index=cols[ci][ok])
        nonpay = pd.Series(paid[d, ci][ok] == 0, index=cols[ci][ok])
        return M, nonpay

    if VAR == "r879":
        def pick(d):
            M, nonpay = base(d)
            thr = M.quantile(0.8)
            sel = sorted(M[(M >= thr) & nonpay].index)
            stats["n_nonpayer"].append(int(nonpay.sum())); stats["n_pick"].append(len(sel))
            if len(sel) < 3:
                stats["spy_months"] += 1
                return ["SPY"], []
            return sel, []
        lo = True
        desc = "过去 252 个交易日没分红的当期成分里，11 个月动量（跳过最近一月）不低于全成分第 80 百分位的等权做多，满仓；合格 <3 只持 SPY"
    else:
        def pick(d):
            M, nonpay = base(d)
            m = M[nonpay]
            stats["n_nonpayer"].append(len(m))
            if len(m) < 20:
                stats["spy_months"] += 1
                return None, None
            L, S = rc.quint(m, lo_good=False)
            stats["n_pick"].append(len(L))
            return L, S
        lo = False
        desc = "只在过去 252 日没分红的当期成分里按 11 个月动量五分位，最高 1/5 多、最低 1/5 空，等权；不分红股 <20 只的月份空仓"
    P = xe.run_portfolio(C, reb, pick, long_only=lo)
    extra = {"basket_stats": {"avg_nonpayers": float(np.mean(stats["n_nonpayer"])),
                              "min_nonpayers": int(np.min(stats["n_nonpayer"])),
                              "avg_picks": float(np.mean(stats["n_pick"])) if stats["n_pick"] else 0.0,
                              "fallback_months": stats["spy_months"]}}
    print("basket:", extra)
    return rc.finish(C, P, NAMES[VAR], VAR, lo, desc, extra=extra)


if __name__ == "__main__":
    import warnings; warnings.filterwarnings("ignore")
    C, mem = xe.load_panel()
    for v in (sys.argv[1:] or ["r879"]):
        rc.summary(v, run(v, C, mem))
