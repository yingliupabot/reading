"""批1：r937、r936。规则见 PRE_REGISTER_batch1.md。用法 python3 backtest_batch1.py [r937|r936]"""
import sys
import numpy as np, pandas as pd


def r937():
    import futures_lib as fl, gate, lib
    N19 = ["CORN_mini", "SOYBEAN_mini", "SOYMEAL", "SOYOIL", "WHEAT_mini", "US5", "US10", "US20", "HEATOIL", "GAS_US_mini", "CRUDE_W_micro", "GASOILINE",
           "LIVECOW", "GOLD", "COPPER", "SILVER", "COFFEE", "COTTON2", "SUGAR11"]
    FX = ["AUD", "GBP", "CAD", "CHF", "JPY", "EUR"]

    def weights(F, cols):
        idx = F["adj"].index; a = F["adj"][cols]; ma = a.rolling(252, min_periods=240).mean()
        p = pd.Series(idx.to_period("M"), idx); last = np.where((p != p.shift(-1)).values)[0]
        w = pd.DataFrame(np.nan, idx, cols)
        for i in last[:-1]:
            s = np.where(a.iloc[i - 1] >= ma.iloc[i - 1], 1.0, -1.0); ok = ma.iloc[i - 1].notna() & F["r"][cols].iloc[i - 1].notna()
            w.iloc[i - 1] = np.where(ok, s, 0.0) / len(cols)
        return w.ffill().fillna(0.0)
    F = fl.load(N19 + FX); w = weights(F, N19); w25 = weights(F, N19 + FX)
    idx = w25.index[w25.index >= "2006-01-01"]; f, _ = lib.rf(idx); q, s = lib.bench(idx)
    x = fl.simulate({k: v.loc[idx, w25.columns] for k, v in F.items()}, w25.loc[idx], f)
    t25 = {k: round(gate.alpha_test(x[2:], b[2:], f[2:], 252)["t_gate"], 3) for k, b in (("QQQ", q), ("SPY", s))}
    fl.grade("r937-mlm-index-futures-trend", {k: v[N19] for k, v in F.items()}, w, "2026-12-26", "月频", ours=True, extra={"t_original_25_with_fx_report_only": t25}); print("     25 个原版", t25)


def r936():
    import xs
    S, guessed = xs.sectors(); div = xs.P["dividends"].fillna(0.0).rolling(252).sum(); sd = xs.R.rolling(252).std(); cnt = xs.R.notna().rolling(252).sum()
    me = xs.month_ends("2005-06-01"); rows, info = {}, []
    for d in me:
        if d.month not in (6, 12):
            continue
        eff = [x for x in me if x > d][:1]
        if not eff:
            continue
        n = [t for t in xs.names_at(d) if cnt.at[d, t] >= 252 and t in S.columns]
        y = (div.loc[d, n] / xs.P["close"].loc[d, n]).sort_values(ascending=False, kind="mergesort"); y = y[y > 0]
        k, pick = {}, []
        for t in y.index:
            g = S.at[d, t]
            if k.get(g, 0) < 10:
                pick.append(t); k[g] = k.get(g, 0) + 1
            if len(pick) == 75:
                break
        low = sd.loc[d, pick].sort_values(kind="mergesort").index[:50]; g = S.loc[d, low]
        w = y[low] / y[low].sum()
        for _ in range(500):
            w = w.clip(0.0005, 0.03); tot = w.groupby(g).sum(); over = tot[tot > 0.25 + 1e-9]
            for z in over.index:
                w[g == z] *= 0.25 / tot[z]
            free = (w < 0.03 - 1e-9) & ~g.isin(tot[tot >= 0.25 - 1e-9].index)
            gap = 1 - w.sum()
            if abs(gap) < 1e-9:
                break
            w[free if free.any() else w.index] *= 1 + gap / w[free if free.any() else w.index].sum()
        # 生效日：选股后的下一个月末收盘；期间退市的不买
        w = w[[np.isfinite(xs.C.at[eff[0], t]) for t in w.index]]; rows[eff[0]] = w / w.sum(); info.append((str(d.date()), round(float(y[low].mean()), 4)))
    xs.judge("r936-sphd-two-stage-dividend-lowvol", rows, "2012-10-18", "月频", extra={"sector_guessed": guessed, "avg_yield_by_ref": info})


if __name__ == "__main__":
    for k in sys.argv[1:] or ["r937", "r936"]:
        globals()[k]()
